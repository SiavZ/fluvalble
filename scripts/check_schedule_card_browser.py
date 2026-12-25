"""Run isolated browser checks: python scripts/check_schedule_card_browser.py [chromium|firefox|webkit].

Requires Playwright and the chosen browser (Chromium when none is named) in the development environment.
No Home Assistant, Bluetooth device or user browser is contacted.
"""

import asyncio
import math
import sys
from pathlib import Path

from playwright.async_api import async_playwright


async def main():
    source = (Path(__file__).resolve().parents[1] / "custom_components/fluvalble/www/schedule-colours.js").read_text()
    async with async_playwright() as playwright:
        engine = sys.argv[1] if len(sys.argv) > 1 else "chromium"
        browser = await getattr(playwright, engine).launch(
            headless=True, args=["--no-sandbox"] if engine == "chromium" else []
        )
        for early in (True, False):
            page = await browser.new_page()
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            await page.set_content("<body></body>")
            if not early:
                await page.evaluate("customElements.define('home-assistant', class extends HTMLElement {})")
            await page.add_script_tag(content=source)
            if early:
                assert await page.evaluate("!window.customCards && !customElements.get('fluval-schedule-colours')")
                # Model the registry handover installed by HA's scoped registry.
                # The real HA 2026.9.2 image was also used to reproduce the race.
                await page.evaluate("""() => {
                    const native=customElements, definitions=new Map();
                    Object.defineProperty(window,'customElements',{value:{
                        get:name=>definitions.get(name),
                        define:(name,component)=>{native.define(name,component);definitions.set(name,component);}
                    }});
                    customElements.define('home-assistant', class extends HTMLElement {});
                }""")
            await page.wait_for_function("!!customElements.get('fluval-schedule-colours')")
            result = await page.evaluate("""async () => {
                const metadata=window.customCards[0];
                const Card=customElements.get(metadata.type);
                // HA's picker awaits this before replacing its spinner.
                const config=await Card.getStubConfig();
                const card=document.createElement(metadata.type);
                const calls=[];
                card.setConfig(config);
                card.hass={callWS:async message=>{
                    calls.push(message);
                    return {refresh_ok:null,fixture:{channels:[]},colour_editor:{auto:null,professional:null}};
                }};
                document.body.append(card);
                const pickerRequests=calls.length;
                card.setConfig({entry_id:'fixture'});
                await new Promise(resolve=>setTimeout(resolve,0));
                return {config,pickerRequests,calls,busy:card.busy};
            }""")
            assert result["config"]["type"] == "custom:fluval-schedule-colours"
            assert result["pickerRequests"] == 0
            assert len(result["calls"]) == 1 and result["calls"][0]["refresh"] is False
            assert result["busy"] == ""
            for count in (4, 5):
                await page.evaluate(
                    """count => {
                    const card=document.querySelector('fluval-schedule-colours');
                    card.fixture={mode:'automatic',channels:Array.from({length:count},(_,i)=>'Emitter '+(i+1)),
                        effect_options:[],effect_windows:0,professional_points:[4,12],night_shutoff:true};
                    card.library={factory:{auto:{},professional:{}},saved:{auto:{},professional:{}}};
                    card.raw={
                        auto:{sunrise:{hour:23,minute:30,ramp:60},sunset:{hour:18,minute:15,ramp:45},
                              sleep:{hour:22,minute:0},day_levels:Array(count).fill(50),night_levels:Array(count).fill(5)},
                        professional:[30,480,900,1380].map(minute=>Object.assign({minute},
                            Object.fromEntries(Array.from({length:count},(_,i)=>['channel_'+(i+1),(i+1)*10]))))
                    };
                    card.mode='automatic';card.render();
                }""",
                    count,
                )
                assert await page.locator(".chart polyline").count() == count
                await page.get_by_role("button", name="Sunrise", exact=False).click()
                assert await page.get_by_label("Start time", exact=True).input_value() == "23:30"
                assert await page.get_by_label("End time", exact=True).input_value() == "00:30"
                await page.keyboard.press("Escape")
                assert await page.locator("dialog").count() == 0
                await page.evaluate("""() => {
                    const card=document.querySelector('fluval-schedule-colours');card.mode='professional';card.render();
                }""")
                await page.get_by_role("button", name="Time point 2, 08:00", exact=False).click()
                assert await page.get_by_label("Start time", exact=True).input_value() == "08:00"
                assert await page.locator("dialog .dot").count() == count
                await page.keyboard.press("Escape")
            await page.add_script_tag(content=source)
            assert await page.evaluate("window.customCards.length") == 1
            await page.evaluate("""() => {
                const card=document.querySelector('fluval-schedule-colours');
                const editor=document.createElement('fluval-schedule-colours-editor');
                editor.devices=[{id:'fixture',name:'Fish tank'},{id:'other',name:'Reef'}];
                editor.setConfig({entry_id:'fixture',title:'My tank'});
                editor.addEventListener('config-changed',event=>{window.savedConfig=event.detail.config;});
                document.body.append(editor);
                card.setConfig({entry_id:'fixture',title:'My tank'});
            }""")
            assert await page.locator("h2").inner_text() == "My tank"
            await page.get_by_label("Fluval light", exact=True).select_option("other")
            assert await page.evaluate("window.savedConfig") == {"entry_id": "other", "title": "My tank"}
            saves = await page.evaluate("""async () => {
                const card=document.querySelector('fluval-schedule-colours'),calls=[];
                const old=card.raw.professional,changed=old.with(0,{...old[0],minute:45});
                card._hass={callWS:async message=>{calls.push(structuredClone(message));return {schedule:changed};}};
                const saved=await card.save('professional',changed);
                const success={saved,calls:calls.length,baseline:calls[0].baseline[0].minute,shown:card.raw.professional[0].minute};
                card._hass={callWS:async ()=>{throw Error('Readback did not confirm');}};
                const refused=await card.save('professional',old);
                const failure={saved:refused,message:card.message,shown:card.raw.professional[0].minute};
                let finish;
                card._hass={callWS:()=>new Promise(resolve=>finish=resolve)};
                const pending=card.save('professional',old);
                // The card is pointed at another light while the old answer is pending.
                card._hass=undefined;card.setConfig({entry_id:'different-fixture'});
                finish({schedule:old});
                return {success,failure,stale:{saved:await pending,raw:card.raw,message:card.message,busy:card.busy}};
            }""")
            assert saves["success"] == {"saved": True, "calls": 1, "baseline": 30, "shown": 45}
            assert saves["failure"] == {"saved": False, "message": "Readback did not confirm", "shown": 45}
            assert saves["stale"] == {"saved": False, "raw": {}, "message": "", "busy": ""}, saves["stale"]
            # The Man screen with entity states, as Home Assistant gives them to the card.
            await page.evaluate("""() => {
                const ids=[1,2,3,4,5].map(i=>'number.c'+i);
                window.card=document.querySelector('fluval-schedule-colours');window.calls=[];
                window.refusal='Write sent, but readback failed. Reload to confirm the result';window.readable=true;
                window.auto={sunrise:{hour:6,minute:0,ramp:60},sunset:{hour:18,minute:0,ramp:60},sleep:null,
                    day_levels:[50,50,50,50,50],night_levels:[5,5,5,5,5]};
                window.light=(levels,mode='manual',admin=true,stored=auto)=>{
                    // The integration switches the light off when every channel is 0.
                    const power=levels.some(Boolean)?'on':'off';
                    const states={'light.l':{state:power,attributes:{}},'select.m':{state:mode,attributes:{}}};
                    levels.forEach((level,i)=>{states[ids[i]]={state:String(level),attributes:{}};});
                    const fixture={mode,channels:ids.map((_,i)=>'Emitter '+(i+1)),effect_options:[],effect_windows:0,
                        professional_points:[4,12],night_shutoff:true,
                        entities:{light:'light.l',mode:'select.m',channels:ids,presets:[],device_id:'device'}};
                    const library={factory:{auto:{},professional:{}},saved:{auto:{},professional:{}}};
                    // The setter is what makes the card follow a mode that was changed elsewhere.
                    card.hass={states,user:{is_admin:admin},
                        callService:async(domain,service,data)=>{
                            calls.push({service,...data});
                            // A light that takes what was sent: Home Assistant reports it just after the answer.
                            if(window.applies&&service==='set_channels')
                                setTimeout(()=>light(ids.map((_,i)=>data['channel_'+(i+1)]??levels[i]),mode,admin,stored),20);
                        },
                        callWS:async message=>{
                            calls.push(message);
                            if(message.type==='fluvalble/save_schedule')throw Error(refusal);
                            return {refresh_ok:readable,fixture,library,colour_editor:{auto:stored,professional:null}};
                        }};
                };
                window.sent=()=>calls.filter(call=>call.service==='set_channels')
                    .map(call=>ids.map((_,i)=>call['channel_'+(i+1)]));
                // The light switched on or off with its levels kept.
                window.power=state=>{
                    card.hass={...card._hass,states:{...card._hass.states,'light.l':{state,attributes:{}}}};
                };
            }""")
            ring, chart = page.locator(".page .ring"), page.locator(".chart")

            async def show(screen, *light):
                await page.evaluate("values=>{calls.length=0;light(...values);}", list(light))
                await screen.wait_for()
                await page.wait_for_function("!card.busy")

            async def sent(count=1):
                await page.wait_for_function("count=>sent().length===count", arg=count)
                await page.wait_for_function("!card.busy")
                return await page.evaluate("sent()")

            async def refused():
                await page.wait_for_function("card.message==='Light is turned off. Please turn it on first.'")
                assert await page.evaluate("sent().length") == 0
                await page.evaluate("card.tell('')")

            async def prompt(level):
                await page.locator(".page [data-key=percent]").click()
                await page.locator("dialog [data-key=number]").fill(str(level))
                await page.locator("dialog").get_by_role("button", name="OK", exact=True).click()

            # With no channel selected the dial keeps the mix.
            await show(ring, [0, 0, 0, 100, 4])
            await ring.press("ArrowDown")
            assert await sent() == [[0, 0, 0, 99, 4]]
            # A light that was then switched off with those levels kept is not turned up by the dial.
            await show(ring, [0, 0, 0, 99, 4])
            await page.evaluate("power('off')")
            await ring.press("ArrowUp")
            await refused()
            await page.locator(".page [data-key=percent]").click()
            await refused()
            assert await page.evaluate("card.dialogs.length") == 0
            # Turned all the way down and up again, the mix is the one from before, also after Reload.
            await show(ring, [100, 50, 30, 5, 4])
            await ring.press("Home")
            assert await sent() == [[0] * 5]
            await show(ring, [0] * 5)
            assert await page.evaluate("card.load()")
            await ring.press("End")
            assert await sent() == [[100, 50, 30, 5, 4]]
            # ...and once more when the light answered and yet stayed dark.
            await show(ring, [0] * 5)
            await ring.press("End")
            assert await sent() == [[100, 50, 30, 5, 4]]
            # A send the light refused leaves the mix alone: the next turn of the dial uses it again.
            await show(ring, [100, 50, 30, 5, 4])
            await ring.press("Home")
            assert await sent() == [[0] * 5]
            await show(ring, [0] * 5)
            await page.evaluate("() => { card._hass.callService=async()=>{throw Error('No answer');}; }")
            await ring.press("End")
            await page.wait_for_function("card.message==='No answer'")
            await show(ring, [0] * 5)
            await ring.press("End")
            assert await sent() == [[100, 50, 30, 5, 4]]
            # A send whose answer was lost though the light took it: the dial switched the light off and may turn it up again.
            await show(ring, [100, 50, 30, 5, 4])
            await page.evaluate("() => { card._hass.callService=async()=>{throw Error('Connection lost');}; }")
            await ring.press("Home")
            await page.wait_for_function("card.message==='Connection lost'")
            await show(ring, [0] * 5)
            await ring.press("End")
            assert await sent() == [[100, 50, 30, 5, 4]]
            # One selected channel turned to 0 switches the light off as well, and the dial may turn it up again.
            await show(ring, [0, 0, 0, 100, 0])
            await page.locator(".page .dots button").nth(3).click()
            await ring.press("Home")
            assert await sent() == [[None, None, None, 0, None]]
            await show(ring, [0] * 5)
            await ring.press("End")
            assert await sent() == [[None, None, None, 100, None]]
            await page.locator(".page .dots button").nth(3).click()
            assert await page.evaluate("card.channel") is None
            # ...and with no channel selected the dial then brings back the last lit mix, not every channel.
            await show(ring, [0, 0, 0, 100, 0])
            await page.locator(".page .dots button").nth(3).click()
            await ring.press("Home")
            assert await sent() == [[None, None, None, 0, None]]
            await show(ring, [0] * 5)
            await page.locator(".page .dots button").nth(3).click()
            await ring.press("End")
            assert await sent() == [[0, 0, 0, 100, 0]]
            # A channel lit alone after the dial went to 0 is the mix from then on.
            await show(ring, [100, 50, 30, 5, 4])
            await ring.press("Home")
            assert await sent() == [[0] * 5]
            await show(ring, [0] * 5)
            await page.locator(".page .dots button").nth(0).click()
            await ring.press("PageUp")
            assert await sent() == [[10, None, None, None, None]]
            await show(ring, [10, 0, 0, 0, 0])
            await ring.press("Home")
            assert await sent() == [[0, None, None, None, None]]
            await show(ring, [0] * 5)
            await page.locator(".page .dots button").nth(0).click()
            await ring.press("End")
            assert await sent() == [[100, 0, 0, 0, 0]]
            assert await page.evaluate("card.channel") is None
            # A mix the light has confirmed leaves no older one behind: the dial does not light a light that something
            # else changed and then switched off.
            await page.evaluate("() => { applies=true; }")
            await show(ring, [100, 50, 30, 5, 4])
            await ring.press("Home")
            assert await sent() == [[0] * 5]
            await ring.press("End")
            assert await sent(2) == [[0] * 5, [100, 50, 30, 5, 4]]
            await page.evaluate("() => { applies=false; }")
            await show(ring, [0, 0, 100, 0, 0])
            await show(ring, [0] * 5)
            await ring.press("End")
            await refused()
            # Nor one whose channels Home Assistant does not report.
            await show(ring, [None] * 5)
            await page.evaluate("power('on')")
            await ring.press("PageUp")
            assert await sent() == [[10] * 5]
            await show(ring, [None] * 5)
            await ring.press("End")
            await refused()
            # A channel that is not reported stays out of what the dial sends, and does not lock a dial turned to 0.
            await show(ring, [100, None, 30, 5, 4])
            await ring.press("ArrowDown")
            assert await sent() == [[99, None, 30, 5, 4]]
            assert not await page.evaluate("calls.some(call=>'channel_2' in call)")
            await ring.press("Home")
            assert await sent(2) == [[99, None, 30, 5, 4], [0, None, 0, 0, 0]]
            await show(ring, [0, None, 0, 0, 0])
            await ring.press("End")
            assert await sent() == [[100, None, 30, 5, 4]]
            # Each light has its own mix: the mix of another light does not unlock this one's dial.
            await show(ring, [100, 50, 30, 5, 4])
            await ring.press("Home")
            assert await sent() == [[0] * 5]
            await show(ring, [0] * 5)
            await page.evaluate("() => { window.config=card.config; card.setConfig({...config,entry_id:'other'}); }")
            await page.wait_for_function("!card.busy")
            await ring.press("End")
            await refused()
            await page.evaluate("() => { card.setConfig(config); }")
            await page.wait_for_function("!card.busy")
            await ring.press("End")
            assert await sent() == [[100, 50, 30, 5, 4]]
            # The percent prompt keeps the mix as the dial does. The same number is sent again, which ends a running
            # effect, and is not taken for a new mix.
            await show(ring, [80, 40, 20, 10, 0])
            await prompt(0)
            assert await sent() == [[0] * 5]
            await show(ring, [0] * 5)
            await prompt(50)
            assert await sent() == [[50, 25, 13, 6, 0]]
            await show(ring, [50, 25, 13, 6, 0])
            await page.evaluate("card._hass.states['light.l'].attributes.effect='Rain'")
            await prompt(50)
            assert await sent() == [[50, 25, 13, 6, 0]]
            await show(ring, [50, 25, 13, 6, 0])
            await page.locator(".page .dots button").nth(0).click()
            await prompt(50)
            assert await sent() == [[50, None, None, None, None]]
            await page.locator(".page .dots button").nth(0).click()
            await ring.press("End")
            assert await sent(2) == [[50, None, None, None, None], [100, 50, 25, 13, 0]]
            assert await page.evaluate("card.channel") is None
            # A fast drag is followed.
            await show(ring, [10] * 5)
            box = await ring.bounding_box()

            def at(level):
                angle = math.radians(135 + level * 2.7)
                return box["x"] + 147.5 + 112.5 * math.cos(angle), box["y"] + 147.5 + 112.5 * math.sin(angle)

            await page.mouse.move(*at(10))
            await page.mouse.down()
            for level in (45, 60, 75):
                await page.mouse.move(*at(level))
            await page.mouse.up()
            assert await sent() == [[75] * 5]
            # Down to 0 and up again in one turn keeps the mix as well.
            await show(ring, [100, 50, 30, 5, 4])
            await page.mouse.move(*at(100))
            await page.mouse.down()
            for level in (75, 50, 25, 0, 10):
                await page.mouse.move(*at(level))
            await page.mouse.up()
            assert await sent() == [[10, 5, 3, 1, 0]]
            # A jump through the gap at the bottom is not a turn of the dial.
            await show(ring, [40] * 5)
            await page.mouse.move(*at(40))
            await page.mouse.down()
            await page.mouse.move(*at(300 / 2.7))
            await page.mouse.up()
            assert await page.evaluate("[sent().length,card.adjusting]") == [0, None]
            # A mode changed elsewhere takes the dial away: the change under way is not sent, by drag or by key.
            await show(ring, [10] * 5)
            await page.mouse.move(*at(10))
            await page.mouse.down()
            await page.mouse.move(*at(50))
            await show(chart, [10] * 5, "automatic")
            await page.mouse.up()
            assert await page.evaluate("[sent().length,card.adjusting]") == [0, None]
            await show(ring, [10] * 5)
            await ring.press("ArrowDown")
            await show(chart, [10] * 5, "automatic", False)
            await page.wait_for_timeout(700)
            assert await page.evaluate("[sent().length,card.adjusting]") == [0, None]
            assert await page.get_by_text("Only an administrator").count() == 1
            # ...and the dial works again afterwards.
            await show(ring, [10] * 5)
            await ring.press("ArrowUp")
            assert await sent() == [[11] * 5]
            # A light that something else switched off is not turned up by the dial.
            await show(ring, [0] * 5)
            await ring.press("End")
            await refused()
            # An error stays when the mode then changes elsewhere.
            await show(ring, [10] * 5)
            await page.evaluate("() => { card._hass.callService=async()=>{throw Error('No answer');}; }")
            await page.locator(".page button.power").click()
            await page.wait_for_function("card.message==='No answer'")
            await show(chart, [10] * 5, "automatic")
            assert await page.evaluate("[card.failed,card.message]") == [True, "No answer"]
            # A press shows at once, before the light has answered: the tab changes, and goes back when the light refuses,
            # also when Home Assistant cannot tell the mode.
            await show(ring, [10] * 5)
            flipped = await page.evaluate("""async () => {
                let refuse;card._hass.callService=()=>new Promise((_,reject)=>{refuse=reject;});
                card._hass.states['select.m']={state:'unavailable',attributes:{}};
                card.shadowRoot.querySelector('.tabs [aria-label=Automatic]').click();
                const during=[card.mode,card.busy,Boolean(card.shadowRoot.querySelector('.chart'))];
                refuse(Error('No answer'));await new Promise(done=>setTimeout(done));
                return [during,card.mode,card.message,Boolean(card.shadowRoot.querySelector('.ring'))];
            }""")
            assert flipped == [["automatic", "Changing the mode…", True], "manual", "No answer", True], flipped
            # Home Assistant can still hold the old mode when the light has answered: one read, and the tab keeps the focus.
            await show(ring, [10] * 5)
            await page.evaluate("""() => {
                const read=card._hass.callWS;
                card._hass.callWS=async message=>{const data=await read(message);data.fixture.mode='automatic';return data;};
                card.shadowRoot.querySelector('.tabs [aria-label=Automatic]').click();
            }""")
            await chart.wait_for()
            await page.wait_for_function("!card.busy")
            accepted = await page.evaluate("""[card.mode,card.message,calls.filter(call=>call.type==='fluvalble/get_schedule').length,
                card.shadowRoot.activeElement?.getAttribute('aria-label')]""")
            assert accepted == ["automatic", "", 1, "Automatic"], accepted
            await show(chart, [10] * 5, "automatic")
            # A light that stayed in its mode says so, also when Home Assistant takes the new mode while the light is read.
            await show(ring, [10] * 5)
            await page.evaluate("""() => {
                const read=card._hass.callWS;
                card._hass.callWS=async message=>{
                    const data=await read(message);
                    card.hass={...card._hass,states:{...card._hass.states,'select.m':{state:'automatic',attributes:{}}}};
                    return data;
                };
                card.shadowRoot.querySelector('.tabs [aria-label=Automatic]').click();
            }""")
            await page.wait_for_timeout(200)
            await page.wait_for_function("!card.busy")
            stayed = await page.evaluate("[card.mode,card.failed,card.message]")
            assert stayed == ["manual", True, "The light stayed in Manual mode. Try again."], stayed
            # ...and a read that then fails says that, and nothing more.
            await page.evaluate("""() => {
                card.hass={...card._hass,callWS:async()=>{throw Error('Read failed');},
                    states:{...card._hass.states,'select.m':{state:'professional',attributes:{}}}};
            }""")
            await page.wait_for_timeout(100)
            await page.wait_for_function("!card.busy")
            assert await page.evaluate("[card.failed,card.message]") == [True, "Read failed"]
            # ...and takes that back when a second read finds the light in the mode that was asked for.
            await show(ring, [10] * 5)
            await page.evaluate("""() => {
                const read=card._hass.callWS;let reads=0;
                card._hass.callWS=async message=>{
                    const data=await read(message);
                    if(reads++)data.fixture.mode='automatic';
                    else card.hass={...card._hass,states:{...card._hass.states,'select.m':{state:'automatic',attributes:{}}}};
                    return data;
                };
                card.shadowRoot.querySelector('.tabs [aria-label=Automatic]').click();
            }""")
            await page.wait_for_timeout(200)
            await page.wait_for_function("!card.busy")
            late = await page.evaluate("[card.mode,card.failed,card.message]")
            assert late == ["automatic", False, ""], late
            # A mode with no stored schedule shows that it is loading while the mode changes.
            await show(ring, [10] * 5)
            loading = await page.evaluate("""async () => {
                let answer;card._hass.callService=()=>new Promise(resolve=>{answer=resolve;});
                card.shadowRoot.querySelector('.tabs [aria-label=Professional]').click();
                const text=card.shadowRoot.querySelector('.empty')?.textContent;answer();return text;
            }""")
            assert loading == "Loading…", loading
            await page.wait_for_timeout(200)
            await page.wait_for_function("!card.busy")
            # A preset shows its press at once too, and loses it when the light refuses.
            await show(ring, [10] * 5)
            pressed = await page.evaluate("""async () => {
                let refuse;card._hass.callService=()=>new Promise((_,reject)=>{refuse=reject;});
                card.fixture.entities.presets=[1,2,3,4].map(slot=>'scene.p'+slot);card.render();
                const row=()=>[...card.shadowRoot.querySelectorAll('.presets button')].map(el=>el.getAttribute('aria-pressed'));
                card.shadowRoot.querySelectorAll('.presets button')[1].click();
                const during=row().join();refuse(Error('No answer'));await new Promise(done=>setTimeout(done));
                return [during,row().join(),card.message];
            }""")
            assert pressed == ["false,true,false,false", "false,false,false,false", "No answer"], pressed
            # So do the power button and a weather effect, also the running effect, which a press ends.
            await show(ring, [10] * 5)
            pressed, asked = await page.evaluate("""async () => {
                let refuse;const asked=[];
                card._hass.callService=(_,service,data)=>new Promise((_,reject)=>{asked.push([service,data.effect]);refuse=reject;});
                card.fixture.effect_options=['Rain','Storm'];
                card._hass.states['light.l'].attributes={effect_list:['Rain','Storm'],effect:'Rain'};card.render();
                const keys=['.power','[aria-label=Rain]','[aria-label=Storm]'],find=key=>card.shadowRoot.querySelector('.page '+key);
                const marks=()=>keys.map(key=>find(key).getAttribute('aria-pressed')).join(),seen=[marks()];
                for(const key of ['.power','[aria-label=Storm]','[aria-label=Rain]']){
                    find(key).click();const during=marks();
                    refuse(Error('No answer'));await new Promise(done=>setTimeout(done));seen.push([during,marks(),card.message]);
                }
                return [seen,asked];
            }""")
            assert asked == [["turn_off", None], ["turn_on", "Storm"], ["turn_on", "off"]], asked
            before, during = "true,true,false", ["false,true,false", "true,false,true", "true,false,false"]
            assert pressed == [before, *[[seen, before, "No answer"] for seen in during]], pressed
            # A dark light shows the press as well, and after the answer the button follows the light again.
            await show(ring, [10] * 5)
            answered = await page.evaluate("""async () => {
                power('off');card._hass.callService=async()=>{};
                const mark=()=>card.shadowRoot.querySelector('.page .power').getAttribute('aria-pressed');
                card.shadowRoot.querySelector('.page .power').click();const seen=[mark()];power('on');
                while(card.busy)await new Promise(done=>setTimeout(done,20));
                seen.push(mark());power('off');return [...seen,mark()];
            }""")
            assert answered == ["true", "true", "false"], answered
            # A weather press on a light that is off marks nothing, and a state that arrives during the wait keeps the mark.
            await show(ring, [10] * 5)
            waiting = await page.evaluate("""async () => {
                const put=state=>{card.hass={...card._hass,states:{...card._hass.states,'light.l':{state,attributes:{effect_list:['Rain','Storm'],effect:null}}}};};
                card.fixture.effect_options=['Rain','Storm'];put('off');
                const storm=()=>card.shadowRoot.querySelector('.page [aria-label=Storm]');
                storm().click();const dark=[storm().getAttribute('aria-pressed'),card.message];
                let refuse;put('on');card._hass.callService=()=>new Promise((_,reject)=>{refuse=reject;});
                storm().click();
                card.hass={...card._hass,states:{...card._hass.states,'number.c1':{state:'33',attributes:{}}}};
                const redrawn=storm().getAttribute('aria-pressed');refuse(Error('No answer'));
                while(card.busy)await new Promise(done=>setTimeout(done,20));
                return [...dark,redrawn];
            }""")
            assert waiting == ["false", "Light is turned off. Please turn it on first.", "true"], waiting
            # The buttons dim only when the light takes longer than a second to answer, with reduced motion too,
            # and a redraw late in the wait does not light them again.
            await show(ring, [10] * 5)
            await page.emulate_media(reduced_motion="reduce")
            dimmed = await page.evaluate("""async () => {
                let answer;card._hass.callService=()=>new Promise(resolve=>{answer=resolve;});
                const look=()=>{const el=card.shadowRoot.querySelector('.power');return [el.disabled,getComputedStyle(el).opacity];};
                card.shadowRoot.querySelector('.power').click();
                const first=look();await new Promise(done=>setTimeout(done,1100));
                const later=look();card.render();const redrawn=look();answer();return [first,later,redrawn];
            }""")
            assert dimmed == [[True, "1"], [True, "0.55"], [True, "0.55"]], dimmed
            await page.emulate_media(reduced_motion="no-preference")
            await page.wait_for_function("!card.busy")
            # A redraw early in the wait leaves them bright.
            await show(ring, [10] * 5)
            assert await page.evaluate("""async () => {
                let answer;card._hass.callService=()=>new Promise(resolve=>{answer=resolve;});
                card.shadowRoot.querySelector('.power').click();
                await new Promise(done=>setTimeout(done,300));card.render();
                const el=card.shadowRoot.querySelector('.power'),seen=[el.disabled,getComputedStyle(el).opacity];
                answer();return seen;
            }""") == [True, "1"]
            await page.wait_for_function("!card.busy")
            # A button that was disabled before the wait stays dim through it.
            await show(ring, [10] * 5)
            assert await page.evaluate("""() => {
                card._hass.states['light.l']={state:'unavailable',attributes:{}};
                card.busy='Working…';card.since=performance.now();card.render();
                const el=card.shadowRoot.querySelector('.power'),seen=[el.disabled,getComputedStyle(el).opacity];
                card.busy='';card.render();return seen;
            }""") == [True, "0.55"]
            # Escape while a dialog's dial is being turned leaves no change under way behind.
            await show(chart, [10] * 5, "automatic")
            await page.get_by_role("button", name="Day light", exact=False).click()
            await page.locator("dialog .ring").press("ArrowUp")
            await page.keyboard.press("Escape")
            assert await page.evaluate("[card.dialogs.length,card.adjusting]") == [0, None]
            # A mode changed elsewhere closes an open dialog, and the card says why.
            await page.get_by_role("button", name="Day light", exact=False).click()
            await show(ring, [10] * 5)
            await page.wait_for_function("card.message==='The light is now in Manual mode.'")
            assert await page.evaluate("card.dialogs.length") == 0
            await show(chart, [10] * 5, "automatic")
            # A write the light did not confirm: the card reads the light again and shows what it has.
            unconfirmed = await page.evaluate("""async () => {
                const changed={...auto,sleep:{hour:22,minute:0}};
                light([10,10,10,10,10],'automatic',true,changed);
                const saved=await card.save('auto',changed);
                return {saved,read:calls.at(-1).refresh,shown:card.raw.auto.sleep,message:card.message};
            }""")
            assert unconfirmed == {
                "saved": False,
                "read": True,
                "shown": {"hour": 22, "minute": 0},
                "message": "The light did not confirm the change. The card now shows what the light has stored; check it.",
            }, unconfirmed
            # ...and says so when the light cannot be read either.
            unread = await page.evaluate("""async () => {
                readable=false;await card.save('auto',{...auto,sleep:{hour:23,minute:0}});readable=true;
                return card.message;
            }""")
            assert unread.startswith("The light did not confirm the change and could not be read again."), unread
            # Another light chosen while the first is read again: its card gets neither the message nor the focus.
            moved = await page.evaluate("""async () => {
                const read=card._hass.callWS,config=card.config,field=document.body.appendChild(document.createElement('input'));
                card._hass.callWS=async message=>{
                    if(message.refresh&&card.config===config)card.setConfig({...config,entry_id:'other'});
                    return read(message);
                };
                field.focus();await card.save('auto',{...auto,sleep:{hour:19,minute:0}});
                await new Promise(done=>setTimeout(done,50));
                const seen=[card.entry,card.message,document.activeElement===field];
                field.remove();card.setConfig(config);return seen;
            }""")
            assert moved == ["other", "", True], moved
            await page.wait_for_function("!card.busy")
            # After a readback that shows something else the dialog stays, and the card shows what Home Assistant has.
            await show(chart, [10] * 5, "automatic")
            await page.get_by_role("button", name="Day light", exact=False).click()
            unsure = await page.evaluate("""async () => {
                const changed={...auto,sleep:{hour:21,minute:0}};
                refusal='Fixture readback did not confirm the saved schedule. Reload before retrying';
                light([10,10,10,10,10],'automatic',true,changed);
                const saved=await card.save('auto',{...auto,sleep:{hour:20,minute:0}},'',auto);
                const result={saved,read:calls.at(-1).refresh,shown:card.raw.auto.sleep,dialogs:card.dialogs.length,
                    message:card.message};
                // Putting the old value back is a change as well: the light has something else now.
                const saves=()=>calls.filter(call=>call.type==='fluvalble/save_schedule').length,before=saves();
                await card.save('auto',auto,'',auto);
                return {...result,again:saves()-before};
            }""")
            assert unsure == {
                "saved": False,
                "read": False,
                "shown": {"hour": 21, "minute": 0},
                "dialogs": 1,
                "message": "The light did not confirm the change. The card shows what the light has stored; you can save again.",
                "again": 1,
            }, unsure
            await page.keyboard.press("Escape")
            # A card that leaves the page stops its preview clock, and offers Preview again when it is put back.
            assert await page.evaluate("""() => {
                card.previewTimer=setInterval(()=>{},1e6);card.render();
                const stop=Boolean(card.shadowRoot.querySelector('.bar .active')),next=card.nextSibling;
                card.remove();document.body.insertBefore(card,next);
                return [stop,card.previewTimer,Boolean(card.shadowRoot.querySelector('.bar .active'))];
            }""") == [True, None, False]
            # The popup of the light entity is this card, also when a second integration shares the device.
            # Other lights, other entities and other views of the standard popup pass untouched.
            # The App button of the device opens the card too, and its Standard view is the light's popup.
            passed = await page.evaluate("""() => {
                const home=document.body.appendChild(document.createElement('home-assistant'));window.passed=[];
                const mine={platform:'fluvalble',device_id:'device'};
                home.hass={...card._hass,entities:{'light.x':{platform:'hue',device_id:'device'},'light.l':mine,'select.m':mine,
                    'button.a':{...mine,translation_key:'app'},'button.i':{...mine,translation_key:'identify'},
                    'button.x':{platform:'hue',device_id:'device',translation_key:'app'}},
                    devices:{device:{config_entries:['other','fixture']}},
                    callWS:async message=>message.type==='fluvalble/colour_editor_devices'
                        ?[{id:'fixture',name:'Fish tank'}]:card._hass.callWS(message)};
                window.addEventListener('hass-more-info',event=>passed.push(event.detail));
                window.tap=detail=>home.dispatchEvent(new CustomEvent('hass-more-info',{detail,bubbles:true,composed:true}));
                const others=[{entityId:'light.x'},{entityId:'select.m'},{entityId:'light.l',view:'settings'},{entityId:null},
                    {entityId:'button.i'},{entityId:'button.x'},{entityId:'button.a',view:'history'}];
                others.forEach(tap);
                const untouched=JSON.stringify(passed)===JSON.stringify(others)&&!document.querySelector('dialog');
                // Two taps before the light is found open one popup.
                tap({entityId:'light.l',view:'info'});tap({entityId:'light.l',view:'info'});
                return [untouched,passed.length];
            }""")
            assert passed == [True, 7], passed
            popup = page.locator("dialog > fluval-schedule-colours")
            await popup.wait_for()
            await page.wait_for_timeout(100)
            assert await popup.count() == 1
            assert await popup.evaluate("card=>card.entry") == "fixture"
            # A tap while the popup is open opens no second one.
            await page.evaluate("tap({entityId:'light.l'})")
            await page.wait_for_timeout(100)
            assert await popup.count() == 1
            # ...and one right after it was closed opens it again.
            await page.evaluate(
                "() => { document.querySelector('dialog').close(); tap({entityId:'light.l',view:'info'}); }"
            )
            await page.wait_for_function("document.querySelectorAll('dialog[open]>fluval-schedule-colours').length===1")
            await page.wait_for_timeout(100)
            assert await popup.count() == 1
            await page.get_by_role("button", name="Standard view").click()
            await page.wait_for_function("!document.querySelector('dialog')")
            assert await page.evaluate("passed.at(-1)") == {
                "entityId": "light.l",
                "view": "info",
                "fluvalStandard": True,
            }
            await page.evaluate("tap({entityId:'button.a'})")
            await popup.wait_for()
            assert await popup.evaluate("card=>card.entry") == "fixture"
            await page.get_by_role("button", name="Standard view").click()
            await page.wait_for_function("!document.querySelector('dialog')")
            assert await page.evaluate("passed.at(-1)") == {"entityId": "light.l", "fluvalStandard": True}
            # The icon of a tile and the Press button of a row press the App button and ask for no popup. Other presses
            # open nothing and ask for nothing.
            quiet = await page.evaluate("""async () => {
                const home=document.querySelector('home-assistant'),asked=passed.length,dispatch=home.dispatchEvent;
                window.presses=[];window.asks=0;
                home.dispatchEvent=function(event){if(event.type==='hass-more-info')asks++;return dispatch.call(this,event);};
                window.fresh=()=>{
                    presses.length=0;asks=0;
                    home.hass={...home.hass,callService:async(...call)=>{presses.push(call);return 'answer';}};
                };
                fresh();window.dispatchEvent(new Event('pointerdown'));
                await home.hass.callService('button','press',{entity_id:'button.i'});
                await home.hass.callService('button','press',{entity_id:'button.x'});
                await home.hass.callService('homeassistant','update_entity',{entity_id:'button.a'});
                await home.hass.callService('light','turn_on');
                await new Promise(done=>setTimeout(done,50));
                return [!document.querySelector('dialog'),passed.length===asked,asks,presses.map(call=>call.slice(0,2).join('.'))];
            }""")
            calls = ["button.press", "button.press", "homeassistant.update_entity", "light.turn_on"]
            assert quiet == [True, True, 0, calls], quiet
            # A press of the App button made in this browser opens the card, once, whatever started the press and however
            # it names the button, and reaches Home Assistant unchanged with its answer.
            for kind, rest in (
                ("pointerdown", [{"entity_id": "button.a"}, None, False, True]),
                ("keydown", [{"entity_id": ["button.a"]}]),
                ("click", [None, {"entity_id": ["button.a"]}]),
            ):
                pressed = await page.evaluate(
                    """async ([type,rest]) => {
                        // Something on the page that keeps the event to itself does not hide the press.
                        const el=document.body.appendChild(document.createElement('i'));
                        el.addEventListener(type,event=>event.stopPropagation());
                        fresh();el.dispatchEvent(new Event(type,{bubbles:true}));el.dispatchEvent(new Event(type,{bubbles:true}));
                        el.remove();
                        const answer=await document.querySelector('home-assistant').hass.callService('button','press',...rest);
                        return [answer,asks,presses.length,presses[0].length,presses[0].slice(2).every((item,i)=>item===rest[i])];
                    }""",
                    [kind, rest],
                )
                assert pressed == ["answer", 1, 1, 2 + len(rest), True], (kind, pressed)
                await popup.wait_for()
                assert await popup.count() == 1
                assert await popup.evaluate("card=>card.entry") == "fixture"
                await page.get_by_role("button", name="Close").click()
                await page.wait_for_function("!document.querySelector('dialog')")
            assert errors == []
            await page.close()
        await browser.close()
    print(
        f"PASS in {engine}: registration, picker, cached selection, 4/5-channel layouts, editor, confirmed, failed and "
        "unconfirmed saves, stale responses, dial mix, fast drag, mode changed elsewhere, administrator note, "
        "presses shown at once, popup of the light and of the App button, a press of the App button"
    )


asyncio.run(main())
