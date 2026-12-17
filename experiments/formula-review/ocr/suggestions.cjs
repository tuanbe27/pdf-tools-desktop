"use strict";
// Offsets are UTF-16 indices, matching JS string slices in the review page.
function suggest(raw) {
  const candidates = [];
  function add(regex, replacement, reason, exclude) {
    if(candidates.length>=64) return;
    for (const m of raw.matchAll(regex)) {
      const [before, target] = m.slice(1);
      const start = m.index + before.length;
      const end = start + target.length;
      if (exclude?.(raw.slice(0,m.index))) continue;
      if (candidates.some(x => x.start < end && start < x.end)) continue;
      candidates.push({start, end, from:target, to:replacement(target), reason});
      if (candidates.length >= 64) return;
    }
  }
  add(/((?<![\p{L}\p{N}.,])\d+(?:,\d+)?[ \t]*)([©Q])(?=$|[^\p{L}\p{N}])/gu, ()=>"Ω", "Sau số đo, có thể là ký hiệu ôm.");
  add(/((?:(?<![\p{L}\p{N}.,])\d+(?:,\d+)?[ \t]*|đơn vị[ \t]+))(um)(?=$|[^\p{L}\p{N}])/giu, ()=>"µm", "Có thể là micromét; đối chiếu ảnh.");
  add(/((?:nhiệt độ)[ \t]+)(AT|At)(?=$|[^\p{L}\p{N}])/gu, ()=>"ΔT", "Trong ngữ cảnh nhiệt độ, có thể là độ biến thiên ΔT.");
  add(/((?:\b|^))(AT|At)(?=[ \t]*=[ \t]*[-+]?\d+(?:[.,]\d+)?[ \t]*°[CF](?!\p{L}))/gu, ()=>"ΔT", "Giá trị có đơn vị nhiệt độ; kiểm tra ΔT.");
  add(/((?:\b|^))(m\/s[°ˆ])(?=$|[^\p{L}\p{N}])/gu, ()=>"m/s²", "Ký hiệu đơn vị bất thường; kiểm tra số mũ ² trên ảnh.");
  add(/((?:tần số góc|vận tốc góc)[^\n.!?]{0,32}?\s)(ø)(?=$|[^\p{L}\p{N}])/giu, ()=>"ω", "Trong ngữ cảnh đại lượng góc, có thể là ω.");
  add(/((?<![\p{L}\p{N}_./-])[-+]?\d+)(\.)(?=\d+[ \t]+(?:km|cm|mm|µm|m|kg|mg|g|s|ms|Hz|kHz|V|A|Ω|kΩ|°C|N|J|W)(?![\p{L}\p{N}]))/gu, ()=>",", "Số đo có đơn vị; kiểm tra dấu phẩy thập phân theo ảnh gốc.",
  (context)=>/(?:phiên bản|version|mã|điều|phần|mục|IP)[ \t]*$/iu.test(context));
  return candidates.sort((a,b)=>a.start-b.start);
}

function project(raw, candidates) {
  return [...candidates].reverse().reduce((s,c)=>s.slice(0,c.start)+c.to+s.slice(c.end),raw);
}

function lowConfidence(raw, blocks) {
  // A single exact, monotonic alignment or no highlights. Do not infer confidence
  // for a repeated word, whitespace, normalized Unicode, or a missing symbol.
  if (!Array.isArray(blocks)) return [];
  let offset=0;
  const spans=[];
  const weakLimit=95;
  for (const block of blocks) for (const paragraph of block.paragraphs || [])
    for (const line of paragraph.lines || []) for(const word of line.words || [])
      for (const symbol of word.symbols || []) {
        if(typeof symbol.text !== "string") return [];
        for (const ch of symbol.text) {
          if (/\s/u.test(ch)) continue;
          while (offset<raw.length && /\s/u.test(raw[offset])) offset++;
          if (!raw.startsWith(ch,offset)) return [];
          const end=offset+ch.length;
          if(Number.isFinite(symbol.confidence) && symbol.confidence>=0 && symbol.confidence<weakLimit){
            const previous=spans.at(-1);
            if(previous?.end===offset) {previous.end=end;previous.confidence=Math.min(previous.confidence,symbol.confidence);}
            else spans.push({start:offset,end,confidence:symbol.confidence});
          }
          offset=end;
        }
      }
  return raw.slice(offset).trim() || spans.length>512 ? [] : spans;
}
module.exports={suggest,project,lowConfidence};
