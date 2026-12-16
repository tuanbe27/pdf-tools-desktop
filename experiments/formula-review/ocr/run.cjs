"use strict";
const fs = require('node:fs');
const path = require('node:path');
const {createWorker, OEM, PSM} = require('tesseract.js');
const {code, langPath, gzip} = require('@tesseract.js-data/vie');

async function run() {
  const [manifest, out] = process.argv.slice(2);
  const inputs = JSON.parse(fs.readFileSync(manifest, 'utf8'));
  const expectedModel = path.join(langPath, 'vie.traineddata.gz');
  fs.accessSync(expectedModel, fs.constants.R_OK); // never fall back to CDN
  const clock = performance.now();
  let peakBytes = process.memoryUsage.rss();
  const sampler = setInterval(() => { peakBytes = Math.max(peakBytes, process.memoryUsage.rss()); }, 25);
  const worker = await createWorker(code, OEM.LSTM_ONLY, {gzip, langPath, cacheMethod:'none'});
  const readyMs = performance.now() - clock;
  const outputs = Object.create(null), timings = [];
  try {
    await worker.setParameters({tessedit_pageseg_mode:PSM.SINGLE_BLOCK});
    for (const {id, file} of inputs) {
      const started = performance.now();
      const {data:{text}} = await worker.recognize(fs.readFileSync(file));
      outputs[id] = text;
      timings.push({id, ms:performance.now()-started});
    }
    peakBytes = Math.max(peakBytes, process.memoryUsage.rss());
  } finally {
    clearInterval(sampler);
    await worker.terminate();
  }
  fs.writeFileSync(out, JSON.stringify(outputs, null, 2)+'\n', {flag:'wx'});
  fs.writeFileSync(path.join(path.dirname(out),'timing.json'),JSON.stringify({
    engine:'Tesseract.js 7.0.0 / Tesseract.js-core 7.0.0 / vie 1.0.0 (4.0.0)',
    node:process.version, image_scale:Number(process.env.GON_PDF_SCALE), worker_count:1, rss_sample_ms:25,
    ready_ms:readyMs, total_ms:performance.now()-clock, sampled_node_peak_rss_bytes:peakBytes,
    timings
  },null,2)+'\n',{flag:'wx'});
}
run().catch(e=>{console.error(e);process.exit(1)});
