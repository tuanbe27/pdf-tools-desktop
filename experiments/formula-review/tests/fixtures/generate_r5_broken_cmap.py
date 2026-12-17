"""Generate the standalone synthetic R5 broken-ToUnicode fixture offline."""
from hashlib import sha256
from pathlib import Path
import re
import sys
import pymupdf as pdf

RANGES = """6 beginbfrange
<11cd> <11d2> <10780>
<11d3> <11fc> <10787>
<11fd> <11ff> <107b2>
<1200> <1205> <107b5>
<1206> <1224> <1df00>
<1225> <122a> <1df25>
endbfrange
"""
TEXT = "Van ban thu nghiem CMap."
FONT_SHA256 = "a0bf60ef0f83c5ed4d7a75d45838548b1f6873372dfac88f71804491898d138f"

def make(font: Path) -> bytes:
    source=font.read_bytes()
    if sha256(source).hexdigest() != FONT_SHA256:
        raise ValueError("Wrong JetBrains Mono font bytes")
    with pdf.open() as d:
        page=d.new_page(width=360,height=130)
        page.insert_font(fontname='SyntheticR5Mono',fontbuffer=source)
        page.insert_text((25,55),TEXT,fontname='SyntheticR5Mono',fontsize=12)
        d.subset_fonts()
        fonts=page.get_fonts(full=True)
        assert len(fonts)==1 and fonts[0][2]=="Type0"
        kind,val=d.xref_get_key(fonts[0][0],"ToUnicode")
        assert kind=="xref"
        ref=int(val.split()[0])
        # Keep the actual CID bytes in the page; author the control CMap ourselves.
        strings=re.findall(rb"<([0-9A-Fa-f]+)>", page.read_contents())
        cid_bytes=bytes.fromhex(b"".join(strings).decode("ascii"))
        codes=[int.from_bytes(cid_bytes[i:i+2],"big") for i in range(0,len(cid_bytes),2)]
        assert len(codes)==len(TEXT)
        mapping=dict(zip(codes,TEXT))
        assert all(mapping[c]==ch for c,ch in zip(codes,TEXT))
        assert all(not 0x11cd <= c <= 0x122a for c in mapping)
        header=(
            "/CIDInit /ProcSet findresource begin\n12 dict begin\nbegincmap\n"
            "/CIDSystemInfo << /Registry (Adobe) /Ordering (UCS) /Supplement 0 >> def\n"
            "/CMapName /Adobe-Identity-UCS def\n/CMapType 2 def\n"
            "1 begincodespacerange\n<0000> <ffff>\nendcodespacerange\n"
        )
        bfchar="".join(f"<{c:04x}> <{ord(ch):04x}>\n" for c,ch in sorted(mapping.items()))
        cm=header+f"{len(mapping)} beginbfchar\n"+bfchar+"endbfchar\n"+RANGES
        cm+="endcmap\nCMapName currentdict /CMap defineresource pop\nend\nend\n"
        assert len(re.findall(r"<[0-9a-fA-F]{5}>",cm))==6
        d.update_stream(ref,cm.encode("ascii"))

        return d.tobytes(garbage=4,deflate=True,no_new_id=True)

if __name__=="__main__":
    output=Path(sys.argv[2]); data=make(Path(sys.argv[1]))
    with pdf.open(stream=data,filetype="pdf") as check:
        assert check[0].get_text().strip()==TEXT
    with output.open("xb") as f: f.write(data)
    print(sha256(data).hexdigest(),len(data))
