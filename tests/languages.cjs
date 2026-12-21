// Exercise the installed module, with a simulated Home Assistant and no BLE access.
const { chromium } = require("playwright");
const assert = require("node:assert/strict");
const path = require("node:path");
const dir = path.resolve("custom_components/terma_moa_blue");

(async () => {
  const browser = await chromium.launch({headless:true, ...(process.env.CHROMIUM_PATH ? {executablePath:process.env.CHROMIUM_PATH} : {channel:"chrome"})});
  try {
    const page = await browser.newPage({viewport:{width:300,height:900}});
    const errors = [];
    page.on("pageerror", e => errors.push(String(e)));
    await page.setContent('<home-assistant></home-assistant><main></main>');
    await page.addScriptTag({type:"module",path:path.join(dir,"thermostat.js")});
    const config = {name:"Žebříky • 2",heaters:["climate.a","climate.b"],sensor:"sensor.room"};
    await page.evaluate(async config => {
      const tag="terma-moa-thermostat", C=await customElements.whenDefined(tag);
      window.card=document.createElement(tag);
      window.editor=C.getConfigElement();
      window.calls=[];
      const meta={platform:"terma_moa_blue",has_entity_name:true,translation_key:"element_climate"};
      window.h={language:"en",config:{language:"cs"},entities:{
        "climate.a":{...meta,name:"Dveře"},
        "climate.b":{...meta,name:"Teplota topné tyče"}
      },states:{
        "sensor.room":{state:"21.3",attributes:{friendly_name:"Vlastní čidlo",unit_of_measurement:"°C"}},
        ...Object.fromEntries(config.heaters.map((id,i)=>[id,{state:i?"off":"heat",entity_id:id,attributes:{
          terma_element:true, current_temperature:32.4, friendly_name:i?"Balkon Teplota topné tyče":"Dveře",
          terma_thermostat:{...config,mode:"auto",element:46,room:24.5,hysteresis:1.2}
        }}]))
      },callService:async(...args)=>{calls.push(args);throw {translation_domain:"terma_moa_blue",translation_key:"access_denied",message:"raw error"};}};
      card.setConfig(config);
      editor.setConfig(config);
      document.querySelector("main").append(card,editor);
      editor.addEventListener("config-changed",()=>calls.push("config-changed"));
      window.applyLocale=(locale)=>{
        h.locale=locale;
        document.querySelector("home-assistant").hass=h;
        card.hass=h;
        editor.hass=h;
      };
      applyLocale({language:"en"});
      card.$("settings").click();
    },config);
    const descriptions=new Set(), nameLabels=new Set();
    for(const language of ["cs","en-GB","sk","pl","de-DE","fr","it","es-419","cs_CZ","nl"]){
      const code=language==="nl"?"en":language.slice(0,2);
      const texts=require(path.join(dir,"translations",code+".json"));
      const result=await page.evaluate(({language,code,original})=>{
        h.config.language=code;
        h.entities["climate.b"].name=original;
        h.states["climate.b"].attributes.friendly_name="Balkon "+original;
        applyLocale({language});
        const root=editor.shadowRoot;
        return {
          manual:card.$("manual").textContent, picker:customCards[0].description,
          heaters:root.querySelector("legend").textContent,
          nameLabel:root.querySelector(".heater-name").firstChild.textContent,
          selected:root.querySelector("select").value,
          checked:root.querySelectorAll("input:checked").length,
          title:card.$("name").textContent,
          name:card.shadowRoot.querySelector(".member span").textContent,
          autoName:card.shadowRoot.querySelector(".member:last-child span").textContent,
          editorName:root.querySelectorAll("fieldset label:not(.heater-name) span")[1].firstChild.textContent,
          threshold:card.$("threshold").textContent, badge:card.shadowRoot.querySelector(".member b").textContent,
          panel:!card.$("panel").hidden,
          fits:document.body.scrollWidth <= window.innerWidth && card.$("panel").scrollWidth<=card.$("panel").clientWidth+1,
          calls:calls.length, config:editor.config,
        };
      },{language,code,original:texts.entity.climate.element_climate.name});
      descriptions.add(result.picker);
      assert(result.nameLabel && result.nameLabel!=="heaterName");
      nameLabels.add(result.nameLabel);
      assert.equal(result.manual,texts.selector.thermostat_mode.options.manual);
      assert.equal(result.heaters,texts.services.thermostat.fields.heaters.name);
      assert.equal(result.selected,config.sensor);
      assert.equal(result.checked,2);
      assert.equal(result.title,config.name);
      assert.equal(result.name,"Dveře");
      assert.equal(result.autoName,"Balkon "+texts.entity.climate.element_climate.name);
      assert.equal(result.editorName,result.autoName);
      assert(result.threshold.includes(code==="en"?"23.3 °C":"23,3 °C"),result.threshold);
      assert(result.badge.endsWith(texts.entity.sensor.operating_mode.state_attributes.mode.state.on));
      assert(result.panel && result.fits,language);
      assert.deepEqual(result.config,config);
      assert.equal(result.calls,0);
    }
    assert.equal(descriptions.size,8);
    assert.equal(nameLabels.size,8);
    const mismatch=await page.evaluate(()=>{
      h.config.language="cs";
      h.entities["climate.b"].name="Teplota topné tyče";
      h.states["climate.b"].attributes.friendly_name="Balkon Teplota topné tyče";
      applyLocale({language:"de"});
      return [card.$("manual").textContent, editor.shadowRoot.querySelector("legend").textContent,
        card.shadowRoot.querySelector(".member:last-child span").textContent,
        card.shadowRoot.querySelector(".member span").textContent, customCards[0].description, calls.length];
    });
    assert.deepEqual(mismatch,["Manual","Heating elements","Balkon Element Temperature","Dveře",
      [...descriptions][1],0]);
    assert.match(await page.locator("#threshold").textContent(),/23\.3 °C/);
    await page.evaluate(()=>{
      h.config.language="de";
      applyLocale({language:"de",number_format:"comma_decimal"});
    });
    assert.match(await page.locator("#threshold").textContent(),/23\.3 °C/);
    await page.locator("#manual").click();
    for (const language of ["de","fr","cs"]) {
      await page.evaluate(language=>{h.config.language=language;applyLocale({language});},language);
      assert.equal(await page.locator("#message").textContent(),
        require(path.join(dir,"translations",language+".json")).exceptions.access_denied.message);
    }
    await page.evaluate(()=>applyLocale({language:"it"}));
    assert.equal(await page.locator("#message").textContent(),
      require(path.join(dir,"translations/en.json")).exceptions.access_denied.message);
    await page.waitForTimeout(500);
    assert.deepEqual(await page.evaluate(()=>calls),[["terma_moa_blue","thermostat",{
      heaters:config.heaters,mode:"manual",room:24.5,element:46,hysteresis:1.2,sensor:config.sensor
    }]]);
    assert.deepEqual(errors,[]);
    console.log("8 languages, locale variants, profile/server mismatch, fallback, settings, errors, service payload and narrow layout passed.");
  } finally {await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
