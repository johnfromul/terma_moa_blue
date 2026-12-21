const {chromium}=require("playwright");
const assert=require("node:assert/strict");
const path=require("node:path");
(async()=>{
  const browser=await chromium.launch({headless:true, ...(process.env.CHROMIUM_PATH ? {executablePath:process.env.CHROMIUM_PATH} : {channel:"chrome"})});
  try {
    for(const width of [360,412]){
      const page=await browser.newPage({viewport:{width,height:740},isMobile:true,hasTouch:true,deviceScaleFactor:2});
      const errors=[];
      page.on("pageerror",e=>errors.push(String(e)));
      await page.setContent('<meta name="viewport" content="width=device-width,initial-scale=1"><body style="margin:10px;background:#171819;height:2300px;padding-top:700px"><main></main></body>');
      await page.addScriptTag({type:"module",path:path.resolve("custom_components/terma_moa_blue/thermostat.js")});
      await page.evaluate(async()=>{
        const tag="terma-moa-thermostat";
        await customElements.whenDefined(tag);
        window.calls=[];
        window.card=document.createElement(tag);
        const heaters=["climate.left","climate.right"];
        const sensor="sensor.room";
        const group={mode:"auto",sensor,heaters,element:50,room:28,hysteresis:1};
        card.setConfig({heaters,sensor});
        card.hass=window.h={language:"cs",states:{[sensor]:{state:"18.4",attributes:{unit_of_measurement:"°C"}},
          ...Object.fromEntries(heaters.map(id=>[id,{state:"heat",attributes:{terma_element:true,terma_thermostat:group}}]))},
          callService:async(domain,name,data)=>calls.push(data)};
        document.querySelector("main").append(card);
        window.scrollTo(0,535);
        window.events=[];
        for(const type of ["pointerdown","pointercancel","pointerup","focusin","touchstart","touchend"])
          card.shadowRoot.addEventListener(type,e=>events.push(type+":"+e.target.id),true);
      });
      const svg=page.locator(".dial svg");
      const box=await svg.boundingBox();
      const p=(x,y)=>({x:box.x+x*box.width/300,y:box.y+y*box.height/274});
      const point=v=>p(150+114*Math.sin((v-45)*Math.PI/20),151-114*Math.cos((v-45)*Math.PI/20));
      const client=await page.context().newCDPSession(page);
      const touch=(type,pos)=>client.send("Input.dispatchTouchEvent",{type,touchPoints:pos?[pos]:[]});
      const before=await page.evaluate(()=>scrollY);
      await touch("touchStart",point(50));
      for(const v of [51,52,53,54,55,56])await touch("touchMove",point(v));
      const during=await page.evaluate(()=>({v:card.$("handleText").textContent,scroll:scrollY,n:calls.length}));
      await touch("touchEnd");
      await page.waitForTimeout(540);
      const after=await page.evaluate(()=>({scroll:scrollY,calls,events,focus:card.shadowRoot.activeElement?.id,highlight:getComputedStyle(card.$("arc")).webkitTapHighlightColor}));
      console.log({width,before,during,after:JSON.stringify(after)});
      assert.equal(during.v,"56");
      assert.equal(during.n,0);
      assert.equal(after.scroll,before);
      assert.equal(after.calls.length,1);
      assert.equal(after.calls[0].element,56);
      assert.equal(after.calls[0].room,28);
      assert.equal(after.calls[0].mode,"adjust");
      assert.equal(after.highlight,"rgba(0, 0, 0, 0)");
      assert.notEqual(after.focus,"arc");
      await touch("touchStart",point(55));
      await touch("touchMove",point(48));
      await touch("touchCancel");
      await page.waitForTimeout(500);
      assert.equal(await page.evaluate(()=>calls.length),1);
      await touch("touchStart",p(150,155));
      for(let y=145;y>=45;y-=10)await touch("touchMove",p(150,y));
      await touch("touchEnd");
      await page.waitForTimeout(200);
      assert.ok(await page.evaluate(()=>scrollY)>before+24);
      assert.equal(await page.evaluate(()=>calls.length),1);
      assert.deepEqual(errors,[]);
      await page.close();
    }
    console.log("Touch checks passed");
  } finally {await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
