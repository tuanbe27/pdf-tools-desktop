const {createWorker, OEM, PSM} = require("tesseract.js");
const {code,langPath,gzip} = require("@tesseract.js-data/vie");
const fs = require("node:fs");
const path = require("node:path");
const folder = path.resolve(process.argv[2]);
const cases = JSON.parse(fs.readFileSync(path.join(folder,"expected.json"),"utf8")).cases;
(async () => {
  const worker = await createWorker(code, OEM.LSTM_ONLY, {langPath,gzip,cacheMethod:"none"});
  const out = {};
  try {
    await worker.setParameters({tessedit_pageseg_mode: PSM.SINGLE_BLOCK});
    for (const {type, image, id} of cases) {
      if (type !== "text") continue;
      if (!/^[AMP]\d{2}-text-(clear|scan)$/.test(id) || image !== "crops/"+id+".png") throw Error(id);
      const img = fs.readFileSync(path.join(folder,image));
      const result = await worker.recognize(img);
      out[id] = result.data.text;
    }
    process.stdout.write(JSON.stringify(out, null, 2)+"\n");
  } finally {
    await worker.terminate();
  }
})().catch(err => { console.error(err); process.exitCode = 1; });