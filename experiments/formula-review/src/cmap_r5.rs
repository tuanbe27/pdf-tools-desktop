//! Bounded, entry-wise ToUnicode reader. Never interprets PostScript or external CMaps.
use std::collections::BTreeMap;
const MAX_STREAM: usize = 1 << 20;
const MAX_CODES: usize = 65_536;

#[derive(Clone, Copy, PartialEq, Eq)]
enum Token<'a> { Word(&'a [u8]), Hex(&'a [u8]), Open, Close }

fn tokens(mut data: &[u8]) -> Vec<Token<'_>> {
    let mut result = Vec::new();
    while let Some(&b) = data.first() {
        if b.is_ascii_whitespace() || b == 0 { data = &data[1..]; continue; }
        if b == b'%' {
            data = &data[data.iter().position(|x| matches!(x, b'\r'|b'\n')).unwrap_or(data.len())..];
            continue;
        }
        match b {
            b'<' if data.get(1) == Some(&b'<') => { data = &data[2..]; }
            b'>' if data.get(1) == Some(&b'>') => { data = &data[2..]; }
            b'<' => {
                let rest = &data[1..];
                if let Some(i) = rest.iter().position(|&c| c == b'>') {
                    result.push(Token::Hex(&rest[..i]));
                    data = &rest[i+1..];
                } else { break; }
            }
            b'[' => { result.push(Token::Open); data = &data[1..]; }
            b']' => { result.push(Token::Close); data = &data[1..]; }
            b'(' => {
                // Literal values in CMap dictionaries are not operators.
                let mut depth = 1usize;
                let mut i = 1usize;
                while i < data.len() && depth != 0 {
                    match data[i] {
                        b'\\' => { i += 1; }
                        b'(' => { depth += 1; }
                        b')' => { depth -= 1; }
                        _ => {}
                    }
                    i += 1;
                }
                data = &data[i.min(data.len())..];
            }
            b')' | b'>' | b'{' | b'}' => { data = &data[1..]; }
            _ => {
                let i = data.iter().position(|&x| x == 0 || x.is_ascii_whitespace() ||
                    b"<>[]()%{}".contains(&x)).unwrap_or(data.len());
                result.push(Token::Word(&data[..i])); data = &data[i..];
            }
        }
    }
    result
}

fn hex(t: Token<'_>, limit: usize) -> Option<Vec<u8>> {
    let Token::Hex(raw) = t else { return None; };
    let mut nibbles = Vec::new();
    for &c in raw {
        if c.is_ascii_whitespace() { continue; }
        nibbles.push((c as char).to_digit(16)? as u8);
        if nibbles.len() > 2*limit { return None; }
    }
    // Do not pad odd nibble strings: these are byte strings carrying character codes,
    // and a five-nibble scalar is not valid UTF-16BE (including after PDF padding).
    if nibbles.is_empty() || nibbles.len()%2 != 0 { return None; }
    Some(nibbles.chunks_exact(2).map(|p| p[0]*16+p[1]).collect())
}
fn num(bytes: &[u8]) -> u32 {
    bytes.iter().fold(0, |code, &b| code * 256 + u32::from(b))
}
fn code(t: Token<'_>) -> Option<(usize,u32)> {
    let b = hex(t,4)?; Some((b.len(),num(&b)))
}
fn dest(b: &[u8]) -> Option<String> {
    if b.is_empty() || b.len()%2 != 0 { return None; }
    let u: Vec<u16> = b.chunks_exact(2).map(|p| u16::from_be_bytes([p[0],p[1]])).collect();
    String::from_utf16(&u).ok()
}
fn advance(b: &mut [u8]) -> bool {
    for digit in b.iter_mut().rev() {
        let (v, overflow) = digit.overflowing_add(1);
        *digit=v;
        if !overflow { return true; }
    }
    false
}

#[derive(Default)]
pub(super) struct Cmap {
    ranges: Vec<(usize,u32,u32)>,
    entries: BTreeMap<(usize,u32),Option<String>>,
    mapped_bytes: usize,
    pub(super) warnings: usize,
}
impl Cmap {
    pub(super) fn bad() -> Self { Self { warnings:1,..Self::default() } }
    fn add(&mut self, key:(usize,u32), mut value:Option<String>) {
        self.mapped_bytes = self.mapped_bytes.saturating_add(value.as_ref().map_or(0,String::len));
        if self.mapped_bytes > MAX_STREAM { value = None; }
        match self.entries.entry(key) {
            std::collections::btree_map::Entry::Vacant(e) => { e.insert(value); }
            std::collections::btree_map::Entry::Occupied(mut e) => {
                if e.get() != &value { e.insert(None); self.warnings += 1; }
            }
        }
    }
    pub(super) fn parse(data:&[u8])->Self {
        if data.len() > MAX_STREAM { return Self::bad(); }
        let ts=tokens(data);
        let mut m=Self::default();
        let mut i=0;
        let mut budget=MAX_CODES;
        while i < ts.len() {
            let (kind,end) = match ts[i] {
                Token::Word(b"begincodespacerange") => (0, b"endcodespacerange".as_slice()),
                Token::Word(b"beginbfchar") => (1,b"endbfchar".as_slice()),
                Token::Word(b"beginbfrange") => (2,b"endbfrange".as_slice()),
                _=>{i+=1;continue;}
            };
            i+=1;
            while i < ts.len() && ts[i] != Token::Word(end) {
                if matches!(ts[i],Token::Word(_)) { m.warnings+=1; break; }
                let Some(first)=ts.get(i).copied() else {break;};
                let Some(second)=ts.get(i+1).copied().filter(|t| !matches!(t,Token::Word(_))) else {m.warnings+=1;i+=1;break;};
                i+=2;
                if kind==1 {
                    if budget==0 {m.warnings+=1;return m;}
                    budget-=1;
                    let value=hex(second,512).and_then(|b| dest(&b));
                    if value.is_none() || code(first).is_none() {m.warnings+=1;}
                    if let Some(c)=code(first){m.add(c,value);}
                    continue;
                }
                let interval=code(first).zip(code(second)).and_then(|((n,a),(k,b))|
                    (n==k && a<=b).then_some((n,a,b)));
                if kind==0 {
                    if let Some(r)=interval.filter(|_|m.ranges.len()<256){m.ranges.push(r);}
                    else {m.warnings+=1;}
                    continue;
                }
                let Some(target)=ts.get(i).copied().filter(|t| !matches!(t,Token::Word(_))) else {m.warnings+=1;break;};
                i+=1;
                let mut array=None;
                if target==Token::Open {
                    let start=i;
                    while i<ts.len() && !matches!(ts[i],Token::Close|Token::Word(_)) {i+=1;}
                    if ts.get(i)!=Some(&Token::Close){m.warnings+=1;break;}
                    array=Some(&ts[start..i]);i+=1;
                }
                let Some((n,a,b))=interval else {m.warnings+=1;continue;};
                let size=u64::from(b)-u64::from(a)+1;
                if size>budget as u64 {m.warnings+=1;continue;}
                budget-=size as usize;
                if let Some(arr)=array {
                    if arr.len()!=size as usize {m.warnings+=1;continue;}
                    for (k,&t) in arr.iter().enumerate(){
                        let value=hex(t,512).and_then(|bytes|dest(&bytes));
                        if value.is_none(){m.warnings+=1;}
                        m.add((n,a+k as u32),value);
                    }
                } else if let Some(mut bytes)=hex(target,512).filter(|b|dest(b).is_some()) {
                    let mut overflow=false;
                    for k in a..=b{
                        let value=(!overflow).then(||dest(&bytes)).flatten();
                        if value.is_none(){m.warnings+=1;}
                        m.add((n,k),value);
                        overflow |= !advance(&mut bytes);
                    }
                } else {
                    m.warnings+=1;
                    for k in a..=b {m.add((n,k),None);}
                }
            }
            if ts.get(i)==Some(&Token::Word(end)){i+=1;}
        }
        m
    }

    pub(super) fn next<'a>(&'a self, bytes:&[u8], default:usize)->(Option<&'a str>,usize) {
        let mut width=0;
        for n in 1..=bytes.len().min(4) {
            let k=num(&bytes[..n]);
            let valid=if self.ranges.is_empty(){self.entries.contains_key(&(n,k))}
            else {self.ranges.iter().any(|&(w,lo,hi)| n==w&&(lo..=hi).contains(&k))};
            if valid {
                if width!=0 {return (None,default.min(bytes.len()));}
                width=n;
            }
        }
        if width==0 {return (None,default.min(bytes.len()));}
        (self.entries.get(&(width,num(&bytes[..width]))).and_then(Option::as_deref),width)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn retains_valid_neighbors_and_extended_unicode() {
        let m=Cmap::parse(b"1 begincodespacerange <0000><ffff> endcodespacerange\n\
          3 beginbfchar <0010><00660069> <0011><D83DDE00> <0012><0061> endbfchar\n\
          3 beginbfrange <0013><0014><10780> <0015><0016><0062> <0017><0019>[<0064><D800><0065>] endbfrange");
        assert_eq!(m.warnings,2);
        for (a,b) in [(0x10,Some("fi")),(0x11,Some("\u{1f600}")),(0x12,Some("a")),
            (0x13,None),(0x14,None),(0x15,Some("b")),(0x16,Some("c")),(0x17,Some("d")),
            (0x18,None),(0x19,Some("e"))] {
            assert_eq!(m.next(&[0,a],2),(b,2));
        }
    }
    #[test]
    fn codespace_consumes_missing_multibyte_without_shifting_following_glyphs() {
        let m=Cmap::parse(b"2 begincodespacerange <00><7f> <8000><ffff> endcodespacerange \
            2 beginbfchar <41><0041> <8001><0042> endbfchar");
        assert_eq!(m.next(&[0x80,0x02,0x41],2),(None,2));
        assert_eq!(m.next(&[0x41,0x80,0x02],2),(Some("A"),1));
        assert_eq!(m.next(&[0x80,0x01],2),(Some("B"),2));
    }
    #[test]
    fn oversized_range_does_not_drop_the_rest() {
        let m=Cmap::parse(b"1 beginbfrange <00000000><ffffffff><0061> endbfrange \
            1 beginbfchar <41><0041> endbfchar");
        assert_eq!(m.warnings,1);
        assert_eq!(m.next(b"A",1),(Some("A"),1));
    }
}
