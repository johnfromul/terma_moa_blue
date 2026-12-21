// Run from the repository root with Node and Playwright installed.
const { chromium } = require("playwright");
const assert = require("node:assert/strict");
const path=require("node:path");
(async()=>{
  const browser=await chromium.launch({headless:true, ...(process.env.CHROMIUM_PATH ? {executablePath:process.env.CHROMIUM_PATH} : {channel:"chrome"})});
  try {
    const page=await browser.newPage({viewport:{width:400,height:760},deviceScaleFactor:1.5});
    const errors=[];
    page.on("pageerror",e=>errors.push(String(e)));
    await page.setContent('<body style="margin:12px;background:#0f1013;font:15px system-ui"></body>');
    for(let i=0;i<2;i++) await page.addScriptTag({type:"module",path:path.resolve("custom_components/terma_moa_blue/thermostat.js")});
    await page.evaluate(async()=>{
      const type="terma-moa-thermostat";
      const C=await customElements.whenDefined(type);
      const ids=["climate.left","climate.right"];
      window.out=[];
      window.h={language:"cs",states:{
        "sensor.room":{state:"21.3",attributes:{friendly_name:"Čidlo v koupelně",unit_of_measurement:"°C"}},
        "climate.room":{state:"heat",attributes:{}},
        ...Object.fromEntries(ids.map((id,i)=>[id,{state:"off",attributes:{terma_element:true,current_temperature:i?32.8:32.4,friendly_name:i?"Pravý žebřík":"Levý žebřík"}}]))
      },callService:async(domain,name,data)=>out.push([domain,name,data])};
      window.editor=C.getConfigElement();
      editor.hass=h;
      window.config={type:"custom:"+type,...C.getStubConfig()};
      editor.setConfig(config);
      window.shortcuts=[];
      for (const type of ["keydown","keypress","keyup"]) {
        document.addEventListener(type,e=>{
          if (/^[a-z]$/i.test(e.key)) shortcuts.push([type,e.key]);
        });
      }
      editor.addEventListener("config-changed",e=>{
        window.config=e.detail.config;
        if (e.composedPath()[0]===editor && editor.shadowRoot.activeElement?.type==="text") {
          setTimeout(()=>{
            editor.setConfig(structuredClone(config));
            editor.hass={...h,entities:{}};
            window.echoes++;
          },0);
        } else editor.setConfig(config);
      });
      window.echoes=0;
      document.body.append(editor);
    });
    const check=page.locator("input[type=checkbox]");
    assert.equal(await check.count(),2);
    await check.nth(0).check(); await check.nth(1).check();
    await page.locator("select").selectOption("sensor.room");
    await page.locator("input:not([type=checkbox]):not(fieldset input)").fill("Koupelna žebříky");
    await page.locator("input:not([type=checkbox]):not(fieldset input)").press("Tab");
    assert.equal(await page.evaluate(()=>window.customCards.length),1);
    assert.deepEqual(await page.evaluate(()=>config.heaters),["climate.left","climate.right"]);
    const names=page.locator("fieldset input[type=text]");
    await names.first().click();
    await page.keyboard.type("Dv");
    await page.waitForFunction(()=>window.echoes>=2,null,{timeout:2500});
    assert(await names.first().evaluate(n=>n.matches(":focus") && n.selectionStart===2));
    await page.keyboard.type("ere",{delay:25});
    await page.keyboard.press("ArrowLeft");
    await page.keyboard.press("Backspace");
    await page.keyboard.insertText("ř");
    await names.last().click();
    await page.keyboard.type("Balkon",{delay:25});
    assert.deepEqual(await page.evaluate(()=>shortcuts),[]);
    assert.deepEqual(await page.evaluate(()=>config.heater_names),{"climate.left":"Dveře","climate.right":"Balkon"});
    assert.equal(await page.evaluate(()=>out.length),0);
    await page.evaluate(()=>{
      editor.remove();
      window.card=document.createElement("terma-moa-thermostat");
      card.setConfig(config);card.hass=h;document.body.append(card);
    });
    assert.equal(await page.evaluate(()=>out.length),0);
    assert.deepEqual(await page.locator(".member span").allTextContents(),["Dveře","Balkon"]);
    await page.evaluate(()=>{
      editor.setConfig(structuredClone(config));
      document.body.append(editor);
    });
    assert.equal(await names.first().inputValue(),"Dveře");
    await names.last().fill("");
    assert.deepEqual(await page.evaluate(()=>config.heater_names),{"climate.left":"Dveře"});
    await page.evaluate(()=>{editor.remove();card.setConfig(config);card.hass=h;});
    assert.deepEqual(await page.locator(".member span").allTextContents(),["Dveře","Pravý žebřík"]);
    assert.equal(await page.evaluate(()=>out.length),0);
    const heading=page.locator("#name"), glow=page.locator("#glow");
    const verifyHeader=async title=>{
      assert.equal(await heading.textContent(),title);
      const label=await heading.boundingBox(), bounds=await page.locator("ha-card").boundingBox();
      const button=await page.locator("#settings").boundingBox();
      assert(Math.abs(label.x+label.width/2-bounds.x-bounds.width/2)<1);
      assert(label.x+label.width<button.x);
      assert.deepEqual(await heading.evaluate(n=>[getComputedStyle(n).fontWeight,getComputedStyle(n).textAlign]),["400","center"]);
    };
    await verifyHeader("Koupelna žebříky");
    const verifyGlow=async opacity=>{
      await page.waitForFunction(value=>getComputedStyle(card.$("glow")).opacity===value,opacity,{timeout:2500});
      assert.equal(await glow.evaluate(n=>getComputedStyle(n).pointerEvents),"none");
    };
    await verifyGlow("0");
    await page.locator("#plus").click();
    await page.locator("#arc").press("ArrowRight");
    await page.locator("#auto").click();
    assert.deepEqual(await page.evaluate(()=>out.at(-1)),["terma_moa_blue","thermostat",{heaters:["climate.left","climate.right"],mode:"auto",room:24.5,element:46,hysteresis:1,sensor:"sensor.room"}]);
    await page.evaluate(()=>{
      const states={...h.states};
      config.heaters.forEach(id=>{
        const s=states[id];
        states[id]={...s,state:"heat",attributes:{...s.attributes,terma_thermostat:out.at(-1)[2]}};
      });
      card.hass=window.h={...h,states};
    });
    await verifyGlow("1");
    if(process.env.PREVIEW)await page.locator("ha-card").screenshot({path:process.env.PREVIEW});
    await page.locator("#settings").click();
    assert.match(await page.locator("#threshold").textContent(),/23,5 °C.*24,5 °C/);
    if(process.env.PREVIEW)await page.locator("ha-card").screenshot({path:process.env.PREVIEW.replace(".png","-settings.png")});
    await page.locator("#hysteresis").press("ArrowRight");
    await page.waitForFunction(()=>out.at(-1)[2].mode==="adjust",null,{timeout:2500});
    assert.equal(await page.evaluate(()=>out.at(-1)[2].hysteresis),1.1);
    await page.locator("#manual").click();
    await page.locator("#off").click();
    assert.equal(await page.evaluate(()=>out.at(-1)[2].mode),"off");
    await page.setViewportSize({width:297,height:790});
    await page.evaluate(()=>{
      card.hass={...h,states:{...h.states,"sensor.room":{...h.states["sensor.room"],state:"unavailable"}}};
    });
    assert(await page.locator("#auto").isDisabled());
    assert(await page.evaluate(()=>document.body.scrollWidth <= window.innerWidth));
    await page.evaluate(()=>{
      card.setConfig({heaters:["climate.left"],name:"<b>Test</b>"});
      card.hass={language:"en",states:{"climate.left":{state:"off",attributes:{terma_element:true}}},callService:h.callService};
    });
    assert.equal(await page.locator("#name").textContent(),"<b>Test</b>");
    assert(await page.locator("#auto").isHidden());
    await page.locator("#manual").click();
    assert.deepEqual(await page.evaluate(()=>out.at(-1)[2].heaters),["climate.left"]);
    await page.evaluate(()=>{
      const ids=["climate.left","climate.right","climate.third","climate.fourth"];
      const states=Object.fromEntries(ids.map((id,i)=>[id,{state:"off",
        attributes:{friendly_name:"Žebřík "+(i+1),terma_element:true,
        terma_thermostat:{presets:[{members:ids,element:49,room:23,hysteresis:0.6}]}}}]));
      window.four={...h, states};
      card.setConfig({heaters:ids,name:"Všechny tyče"});
      card.hass=four;
    });
    assert.equal(await page.locator(".member").count(),4);
    assert.equal(await page.locator("#handleText").textContent(),"49");
    await page.locator("#manual").click();
    assert.equal(await page.evaluate(()=>out.at(-1)[2].heaters.length),4);
    await page.evaluate(()=>{
      const states={...four.states};
      states["climate.left"]={state:"heat",attributes:{terma_element:true,
        terma_thermostat:{heaters:["climate.left"],mode:"manual",element:41,hysteresis:1,room:21}}};
      card.hass={...four,states};
    });
    assert(await page.locator("#manual").isDisabled());
    await verifyGlow("1"); // One heater is still in heat mode.
    const count=await page.evaluate(()=>out.length);
    await page.evaluate(()=>{card.hass=four;});
    await verifyGlow("0");
    await page.evaluate(()=>card.setConfig({...card.config,name:"  "}));
    await verifyHeader("Terma MOA Blue");
    const long="Koupelna v přízemí – žebříky u dveří a u balkonu";
    await page.evaluate(name=>card.setConfig({...card.config,name}),long);
    await verifyHeader(long);
    assert.equal(await page.evaluate(()=>out.length),count);
    assert.deepEqual(errors,[]);
    console.log("Card and editor passed.");
  } finally {await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
