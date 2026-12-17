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
pub(crate) fn rebuild(glyphs:&[&Glyph],rules:&[Rect],bounds:Rect)->Option<String>{
    if glyphs.iter().any(|g| !matches!(g.route.source(),"text-layer"|"text-layer-converted")) {
        return None;
    }
    if glyphs.len()<2||glyphs.len()>64||glyphs.iter().any(|g|!g.math||atom(g).is_none()){return None;}
    let bars:Vec<_>=rules.iter().copied().filter(|b|b[1]>bounds[1]&&b[3]<bounds[3]&&h_overlap(*b,bounds)>0.&&viable(glyphs,b)).collect();
    if bars.len()>2{return None;}
    if bars.is_empty(){script(glyphs)}
    else{fraction(glyphs,&bars,2)}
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
    #[test]fn raised_and_lowered(){
        let (x,t,d)=(g("x",[4.,9.,11.,20.]),g("2",[11.,5.,15.,12.]),g("3",[11.,16.,15.,23.]));
        assert_eq!(rebuild(&[&x,&t],&[],[4.,5.,15.,20.]).as_deref(),Some("x^{2}"));
        assert_eq!(rebuild(&[&x,&d],&[],[4.,9.,15.,23.]).as_deref(),Some("x_{3}"));
    }
}
