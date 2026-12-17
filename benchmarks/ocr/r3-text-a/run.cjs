"use strict";
const fs = require("node:fs");
const path = require("node:path");
const os = require("node:os");
const crypto = require("node:crypto");
const {createRequire} = require("node:module");
const {performance} = require("node:perf_hooks");

async function main() {
  const [manifestPath, newOutput, modelRoot, runtimeDir, modelVariant, trainedSha] = process.argv.slice(2);
  let modelDir = modelRoot;
  if (!runtimeDir || ![manifestPath, newOutput, modelDir, runtimeDir].every(path.isAbsolute)) throw Error("Use four absolute paths.");
  const {config, items, preprocessingMs} = JSON.parse(fs.readFileSync(manifestPath, "utf8").replace(/^\uFEFF/,""));
  if (!["vie","vie+eng","vie+grc"].includes(config.language) || ![6,7].includes(config.psm) || ![0,2].includes(config.threshold) || ![0,1].includes(config.spaces)) throw Error("Unexpected config");
  if (!items.length || items.length > 68 || new Set(items.map(item=>item.id)).size!==items.length || items.some(({file,id})=>!path.isAbsolute(file)||!/^([AMPH]\d\d)-text-(clear|scan)$/.test(id))) throw Error("Unexpected dev manifest");
  const req = createRequire(path.join(runtimeDir, "package.json"));
  const {createWorker, OEM} = req("tesseract.js");
  const versions = Object.fromEntries(["tesseract.js","tesseract.js-core"].map(name => [name,JSON.parse(fs.readFileSync(path.join(runtimeDir,"node_modules",name,"package.json"),"utf8")).version]));
  const expected = {vie:"164d9bed7e5a6444586d39434cc1adf4df976cfe23cffd6468e444c94703640a",eng:"7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2",grc:"57b735557eeb67503803cf9f99786dd0b62417931352601952a0b1a23b6c4759"};
  if (modelVariant) {
    if (config.language !== "vie" || config.name !== "scan15") throw Error("Model comparison requires scan15 and vie.");
    if (!["current-int","initial-float","finetuned-int"].includes(modelVariant)) throw Error("Unexpected local model variant.");
    if (modelVariant === "initial-float") expected.vie = "b6b49293d95d0b6dbd8780174627e82c75be957b6f4ed9862155540d6b00bb45";
    if (modelVariant === "finetuned-int") {
      if (!/^[0-9a-f]{64}$/.test(trainedSha ?? "")) throw Error("Pin the candidate SHA-256 before benchmarking.");
      expected.vie = trainedSha;
    }
    modelDir = path.resolve(modelDir, modelVariant);
  }
  const modelHashes = {};
  const modelBytes = {};
  for (const lang of config.language.split("+")) {
    const file = path.join(modelDir, lang + ".traineddata");
    const actual = crypto.createHash("sha256").update(fs.readFileSync(file)).digest("hex");
    modelBytes[lang] = fs.statSync(file).size;
    if (actual !== expected[lang]) throw Error("Unverified local language data: " + lang);
    modelHashes[lang] = actual;
  }
  const start = performance.now();
  let peak = process.memoryUsage.rss();
  const sampler = setInterval(()=>{peak=Math.max(peak,process.memoryUsage.rss())},25);
  let worker;
  const predictions = Object.create(null);
  const timings = [];
  let ready;
  try {
    worker = await createWorker(config.language, OEM.LSTM_ONLY, {langPath:modelDir, gzip:false, cacheMethod:"none"});
    if (config.lexicon) {
      const patterns = [];
      for (const whole of [1,2,3,4]) for (const part of [1,2,3]) patterns.push("\\d".repeat(whole)+","+ "\\d".repeat(part));
      await worker.writeText("/stem.user-patterns", patterns.join("\n")+"\n\n");
      await worker.writeText("/stem.user-words", ["Ω","kΩ","MΩ","µm","m/s²","m/s³","ΔT","J/(kg·K)","°C","Hz","kHz"].join("\n")+"\n");
      await worker.reinitialize(config.language, OEM.LSTM_ONLY, "user_words_file /stem.user-words\nuser_patterns_file /stem.user-patterns\n");
    }
    await worker.setParameters({tessedit_pageseg_mode:String(config.psm), preserve_interword_spaces:String(config.spaces), thresholding_method:String(config.threshold)});
    ready = performance.now()-start;
    for (const {id,file} of items) {
      const at = performance.now();
      const {data:{text}} = await worker.recognize(fs.readFileSync(file));
      predictions[id] = text;
      timings.push({id, ms:performance.now()-at});
    }
    peak = Math.max(peak,process.memoryUsage.rss());
  } finally {
    if (worker) await worker.terminate();
    clearInterval(sampler);
  }
  const result = {config, ...(modelVariant ? {model_variant:modelVariant,model_bytes:modelBytes} : {}), model_sha256:modelHashes, engine:versions, node:process.version,
    os:{platform:os.platform(),arch:os.arch(),release:os.release(),cpu:os.cpus()[0]?.model,ram_bytes:os.totalmem()},
    worker_count:1, rss_sample_ms:25, sampled_node_peak_rss_bytes:peak,
    preprocess_ms:preprocessingMs, ready_ms:ready, total_ms:performance.now()-start, timings};
  fs.mkdirSync(newOutput);
  for (const [name,data] of [["predictions",predictions],["timing",result]]) fs.writeFileSync(path.join(newOutput,name+".json"),JSON.stringify(data,null,2)+"\n",{flag:"wx"});
}
main().catch(error=>{ console.error(error); process.exit(1); });
