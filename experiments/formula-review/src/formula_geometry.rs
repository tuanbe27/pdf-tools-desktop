//! Deliberately small position-only reconstruction. Unsupported shapes abstain.
use crate::{formula_check::glyph_char,pdf_route::Rect,pdf_text::Glyph};
fn middle(r:Rect)->f64{(r[1]+r[3])*0.5}
fn midx(r:Rect)->f64{(r[0]+r[2])*0.5}
fn height(r:Rect)->f64{r[3]-r[1]}
fn width(r:Rect)->f64{r[2]-r[0]}
fn ordered<'a>(g:&[&'a Glyph])->Vec<&'a Glyph>{
    let mut v=g.to_vec();v.sort_by(|a,b|a.bbox_pt[0].total_cmp(&b.bbox_pt[0]));v
}
fn atom(g:&Glyph)->Option<String>{
    let mut cs=g.text.chars();
    let c=glyph_char(cs.next()?)?;
    if cs.next().is_some(){return None;}
    let s=match c{
      'α'=>r"\alpha",'β'=>r"\beta",'γ'=>r"\gamma",'δ'=>r"\delta",'ε'=>r"\epsilon",
      'θ'=>r"\theta",'λ'=>r"\lambda",'μ'=>r"\mu",'π'=>r"\pi",'ρ'=>r"\rho",
      'σ'=>r"\sigma",'φ'=>r"\phi",'ω'=>r"\omega",'Ω'=>r"\Omega",'Δ'=>r"\Delta",
      '×'=>r"\times",'·'=>r"\cdot",'÷'=>r"\div",'≤'=>r"\leq",'≥'=>r"\geq",
      _ if c.is_ascii_alphanumeric() || "+-.,=".contains(c)=>return Some(c.to_string()),
      _=>return None,
    };
    // A space is a LaTeX control-word delimiter, not mathematical content.
    Some(format!("{s} "))
}
fn flat(items:&[&Glyph])->Option<String>{
    let gs=ordered(items);
    let first=gs.first()?.bbox_pt;
    let mut right=first[0];
    let mut result=String::new();
    for g in gs{
        let b=g.bbox_pt;
        if (middle(first)-middle(b)).abs()>0.26*height(first)
            || b[0]<right-0.30*width(b)||b[0]>right+0.7*height(first){return None;}
        result.push_str(&atom(g)?);right=b[2];
    }
    Some(result)
}
fn h_overlap(x:Rect,y:Rect)->f64{x[2].min(y[2])-x[0].max(y[0])}
fn viable<'b>(items:&[&Glyph],b:&'b Rect)->bool{
    let mids=items.iter().filter(|g|h_overlap(g.bbox_pt,*b)>0.).map(|g|middle(g.bbox_pt));
    mids.clone().any(|y|y<middle(*b)-1.)&&mids.clone().any(|y|y>middle(*b)+1.)
}
fn fraction(items:&[&Glyph],bars:&[Rect],levels:u8)->Option<String>{
    if levels==0{return None;}
    let max=bars.iter().filter(|b|viable(items,b)).max_by(|a,b|width(**a).total_cmp(&width(**b)))?;
    let y=middle(*max);let mut upper=Vec::new();let mut lower=Vec::new();let mut prefix=Vec::new();
    for &g in items{
        let b=g.bbox_pt;
        if b[2]<=max[0]+0.8 && midx(b)<max[0] && (middle(b)-y).abs()<=0.48*height(b) {
            prefix.push(g);continue;
        }
        if midx(b)<max[0]-0.6 || midx(b)>max[2]+0.6{return None;}
        if middle(b)<y-1.{upper.push(g);}
        else if middle(b)>y+1.{lower.push(g);}
        else{return None;}
    }
    if upper.is_empty()||lower.is_empty(){return None;}
    let mut outer=String::new();
    if !prefix.is_empty(){
        if max[0]-prefix.iter().map(|g|g.bbox_pt[2]).fold(0.,f64::max)>7. {return None;}
        outer=flat(&prefix)?;
        let digits=outer.strip_prefix('-').unwrap_or(&outer);
        if outer!="-"&&(digits.is_empty()||!digits.chars().all(|c|c.is_ascii_digit())){return None;}
    }
    let sub=|which:&[&Glyph],above:bool|{
        let possible:Vec<_>=bars.iter().copied().filter(|b|*b!=*max &&
            (if above{middle(*b)<y-1.}else{middle(*b)>y+1.})&&viable(which,b)).collect();
        if possible.is_empty(){flat(which)}
        else if possible.len()==1{fraction(which,&possible,levels-1)}
        else{None}
    };
    let num=sub(&upper,true)?;let den=sub(&lower,false)?;
    Some(format!("{outer}\\frac{{{num}}}{{{den}}}"))
}
fn script_shape<'a>(items:&[&'a Glyph])->Option<(&'a Glyph,Vec<&'a Glyph>,char)>{
    let gs=ordered(items);let (base,rest)=gs.split_first()?;
    let b=base.bbox_pt;let a=rest.first()?.bbox_pt;
    if rest.len()>8||a[0]<b[0]+0.5*width(b)||a[0]>b[2]+0.4*height(b)
        || rest.iter().any(|g|height(g.bbox_pt)>0.85*height(b)
            || (middle(g.bbox_pt)-middle(a)).abs()>0.26*height(a)){return None;}
    let dy=middle(a)-middle(b);
    let op=if dy < -0.19*height(b){'^'}else if dy > 0.19*height(b){'_'}else{return None;};
    Some((*base,rest.to_vec(),op))
}
pub(crate) fn script_candidate(items:&[&Glyph])->bool{
    items.iter().all(|g|g.math)&&script_shape(items).is_some()
}
fn script(items:&[&Glyph])->Option<String>{
    let (base,rest,op)=script_shape(items)?;
    let base=atom(base)?;let exp=flat(&rest)?;
    Some(format!("{base}{op}{{{exp}}}"))
}
pub(crate) fn rebuild_basic(glyphs:&[&Glyph],rules:&[Rect],bounds:Rect)->Option<String>{
    if glyphs.iter().any(|g| !matches!(g.route.source(),"text-layer"|"text-layer-converted")) {
        return None;
    }
    if glyphs.len()<2||glyphs.len()>64||glyphs.iter().any(|g|!g.math||atom(g).is_none()){return None;}
    let bars:Vec<_>=rules.iter().copied().filter(|b|b[1]>bounds[1]&&b[3]<bounds[3]&&h_overlap(*b,bounds)>0.&&viable(glyphs,b)).collect();
    if bars.len()>2{return None;}
    if bars.is_empty(){script(glyphs)}
    else{fraction(glyphs,&bars,2)}
}
fn script_suffix(base:Rect, end:f64, tail:&[&Glyph])->Option<(char,String)>{
    let h=height(base);
    let sorted=ordered(tail);
    if sorted.len()>8{return None;}
    let first=sorted.first()?.bbox_pt;
    let dy=middle(first)-middle(base);
    if first[0]<end-0.4 || first[0]>end+h*0.38
        || sorted.iter().any(|g| height(g.bbox_pt)>h*0.82) || dy.abs()<h*0.22 {
        return None;
    }
    Some((if dy<0.{'^'}else{'_'},flat(&sorted)?))
}
fn within(glyphs:&[&Glyph])->Option<Rect>{
    glyphs.iter().map(|g|g.bbox_pt).reduce(|a,b|[a[0].min(b[0]),a[1].min(b[1]),a[2].max(b[2]),a[3].max(b[3])])
}
fn scripted_group(glyphs:&[&Glyph],bars:&[Rect])->Option<String>{
    let gs=ordered(glyphs);
    let open=gs.iter().position(|g|g.text=="(")?;
    let close=gs.iter().position(|g|g.text==")")?;
    if open>1 || close<=open+1 || gs.iter().filter(|g|g.text=="("||g.text==")").count()!=2{return None;}
    let left=gs[open].bbox_pt;let right=gs[close].bbox_pt;
    if (middle(left)-middle(right)).abs()>0.18*height(left).min(height(right)){return None;}
    let prefix=if open==0{""}else{
        let minus=gs[0].bbox_pt;
        if atom(gs[0]).as_deref()!=Some("-") || (middle(left)-middle(minus)).abs()>0.28*height(left)
            || left[0]-minus[2]>0.65*height(left){return None;}
        "-"
    };
    let body=&gs[open+1..close];
    if body.iter().any(|g|midx(g.bbox_pt)<=midx(left)||midx(g.bbox_pt)>=midx(right)){return None;}
    let value=if bars.is_empty(){flat(body)?}else{fraction(body,bars,2)?};
    let (op,script)=script_suffix([left[0],left[1],right[2],left[3]],right[2],&gs[close+1..])?;
    Some(format!("{prefix}({value}){op}{{{script}}}"))
}
fn scripted_whole_fraction(glyphs:&[&Glyph],bars:&[Rect])->Option<String>{
    if bars.len()!=1{return None;}
    let bar=bars[0];
    // The raised group is outside the bar's right edge. A script under the
    // horizontal span of the bar may belong to the numerator; do not hoist it.
    let (tail,body):(Vec<_>,Vec<_>)=glyphs.iter().copied().partition(|g|
        g.bbox_pt[0]>=bar[2]-0.4 && midx(g.bbox_pt)>bar[2]+0.4);
    let bb=within(&body)?;
    let top=body.iter().filter(|g|middle(g.bbox_pt)<middle(bar)-1.)
        .map(|g|g.bbox_pt[1]).min_by(f64::total_cmp)?;
    let script_top=within(&tail)?;
    if !viable(&body,&bar)|| script_top[1]>=top-0.5 {return None;}
    let value=fraction(&body,bars,1)?;
    if !value.starts_with(r"\frac{"){return None;}
    let (op,script)=script_suffix(bb,bar[2],&tail)?;
    if op!='^'{return None;}
    Some(format!("({value})^{{{script}}}"))
}
pub(crate) fn rebuild_with_proof(glyphs:&[&Glyph],rules:&[Rect],bounds:Rect)->Option<(String,bool)>{
    if glyphs.len()<2 || glyphs.len()>64 || glyphs.iter().any(|g|
        !g.math || !matches!(g.route.source(),"text-layer"|"text-layer-converted")
        || (atom(g).is_none() && g.text!="(" && g.text!=")")){return None;}
    let bars:Vec<_>=rules.iter().copied().filter(|b|
        b[1]>bounds[1]&&b[3]<bounds[3]&&h_overlap(*b,bounds)>0.&&viable(glyphs,b)).collect();
    if bars.len()>2{return None;}
    if glyphs.iter().any(|g|g.text=="("||g.text==")"){return scripted_group(glyphs,&bars).map(|s|(s,true));}
    // Preserve basic shapes; do not let an alternative interpretation turn a
    // grouped numerator into a confidently wrong whole-fraction exponent.
    rebuild_basic(glyphs,rules,bounds).map(|s|(s,true)).or_else(||
        // A short bar may be a crop/geometry artefact; no explicit delimiters
        // prove scope here. Use this to flag a conflict, never to approve.
        scripted_whole_fraction(glyphs,&bars).map(|s|(s,false)))
}
#[cfg(test)]
fn rebuild(glyphs:&[&Glyph],rules:&[Rect],bounds:Rect)->Option<String>{
    rebuild_with_proof(glyphs,rules,bounds).map(|(s,_)|s)
}
#[cfg(test)]
mod tests{
    use super::*;
    use crate::pdf_text::TextRoute;
    fn g(t:&str,r:Rect)->Glyph{
        Glyph{bbox_pt:r,text:t.into(),font:"Math".into(),math:true,code_hex:"01".into(),
            has_to_unicode:true,stream_index:0,route:TextRoute::Native}
    }
    #[test]fn true_mixed_and_nesting(){
        let (n,d,m)=(g("1",[10.,1.,15.,8.]),g("3",[10.,13.,15.,19.]),g("2",[4.,6.,10.,15.]));
        let bar=[10.,9.,15.5,10.];
        assert_eq!(rebuild(&[&m,&n,&d],&[bar],[4.,1.,16.,19.]).as_deref(),Some(r"2\frac{1}{3}"));
        let lower=g("5",[9.,26.,14.,33.]);
        let bars=[bar,[8.,22.,16.,23.]];
        assert_eq!(rebuild(&[&n,&d,&lower],&bars,[8.,1.,16.,33.]).as_deref(),Some(r"\frac{\frac{1}{3}}{5}"));
        let unparsed=g("√",[4.,3.,8.,21.]);
        assert!(rebuild(&[&unparsed,&n,&d],&[bar],[4.,1.,16.,21.]).is_none());
    }
    #[test]fn rejects_unmapped_even_if_the_placeholder_looks_valid() {
        let n=g("5",[10.,1.,15.,8.]);
        let d=g("7",[10.,13.,15.,19.]);
        let mut bad=g("2",[15.,0.,17.,6.]);
        bad.route=TextRoute::MissingMap;
        let bar=[10.,9.,15.5,10.];
        assert!(rebuild(&[&n,&d],&[bar],[10.,1.,16.,19.]).is_some());
        assert!(rebuild(&[&n,&d,&bad],&[bar],[10.,0.,17.,19.]).is_none());
        let unknown=g("√",[8.,2.,10.,12.]);
        assert!(rebuild(&[&n,&d,&unknown],&[bar],[8.,1.,16.,19.]).is_none());
    }
    #[test]fn scope_of_fraction_exponent_is_not_interchangeable() {
        let n=g("5",[10.,9.,15.,17.]);let d=g("7",[10.,23.,15.,31.]);
        let t=g("2",[15.1,5.,19.,11.]);
        assert_eq!(rebuild(&[&n,&d,&t],&[[10.,19.,15.05,20.]],[10.,5.,19.,31.]).as_deref(),
            Some(r"(\frac{5}{7})^{2}"));
        assert_eq!(rebuild_with_proof(&[&n,&d,&t],&[[10.,19.,15.05,20.]],[10.,5.,19.,31.]).map(|(_,proof)|proof),Some(false));
        // The numerator's raised digit is above and inside the longer bar.
        // Abstention is preferable to asserting the entire fraction is squared.
        assert_ne!(rebuild(&[&n,&d,&t],&[[10.,19.,20.,20.]],[10.,5.,20.,31.]).as_deref(),
            Some(r"(\frac{5}{7})^{2}"));
    }
    #[test]fn explicit_group_distinguishes_an_external_minus_and_internal_minus(){
        let open=g("(",[10.,12.,14.,26.]);let minus=g("−",[14.,13.,17.,24.]);
        let x=g("x",[17.,12.,24.,26.]);let close=g(")",[24.,12.,27.,26.]);
        let exp=g("2",[27.2,8.,32.,15.]);let sub=g("4",[27.,24.,32.,31.]);
        let before=g("−",[5.,13.,10.,24.]);
        assert_eq!(rebuild(&[&open,&minus,&x,&close,&exp],&[],[10.,8.,32.,26.]).as_deref(),Some("(-x)^{2}"));
        assert_eq!(rebuild(&[&before,&open,&x,&close,&exp],&[],[5.,8.,32.,26.]).as_deref(),Some("-(x)^{2}"));
        assert_eq!(rebuild(&[&open,&x,&close,&sub],&[],[10.,12.,32.,31.]).as_deref(),Some("(x)_{4}"));
    }
    #[test]fn raised_and_lowered(){
        let (x,t,d)=(g("x",[4.,9.,11.,20.]),g("2",[11.,5.,15.,12.]),g("3",[11.,16.,15.,23.]));
        assert_eq!(rebuild(&[&x,&t],&[],[4.,5.,15.,20.]).as_deref(),Some("x^{2}"));
        assert_eq!(rebuild(&[&x,&d],&[],[4.,9.,15.,23.]).as_deref(),Some("x_{3}"));
    }
}
