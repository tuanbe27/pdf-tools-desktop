//! Byte decoding for explicitly identified one-byte Vietnamese legacy fonts.
//! All mapped letters are precomposed Unicode scalars (NFC).
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub(super) enum LegacyFont {
    Tcvn3 { uppercase_face: bool },
    Vni,
}

impl LegacyFont {
    pub(super) fn identify(name: &str) -> Option<Self> {
        let bare = match name.as_bytes().get(..7) {
            Some(prefix) if prefix[6] == b'+' && prefix[..6].iter().all(u8::is_ascii_uppercase) => {
                &name[7..]
            }
            _ => name,
        };
        let low = bare.to_ascii_lowercase();
        if let Some(family) = low.strip_prefix(".vn") {
            let family = family.split(',').next().unwrap_or(family);
            let family = ["-bolditalic", "-bold", "-italic"]
                .iter()
                .find_map(|style| family.strip_suffix(style))
                .unwrap_or(family);
            return (!family.is_empty() && family.bytes().any(|ch| ch.is_ascii_alphabetic()))
                .then_some(Self::Tcvn3 { uppercase_face: family.ends_with('h') });
        }
        low.strip_prefix("vni-")
            .filter(|family| family.bytes().any(|ch| ch.is_ascii_alphabetic()))
            .map(|_| Self::Vni)
    }

    pub(super) fn single(self, byte: u8) -> Option<char> {
        if (b' '..=b'~').contains(&byte) {
            return Some(char::from(byte));
        }
        match self {
            Self::Tcvn3 { uppercase_face } => {
                // Canonical TCVN3 standalone capitals. Letters with tone
                // usually share their byte with the lowercase form; an H
                // face is the additional, explicit uppercase evidence.
                if (0xa1..=0xa7).contains(&byte) {
                    return "ĂÂÊÔƠƯĐ".chars().nth(usize::from(byte - 0xa1));
                }
                let i = TCVN_BYTES.iter().position(|&b| b == byte)?;
                let ch = TCVN_LOWER.chars().nth(i)?;
                if uppercase_face {
                    ch.to_uppercase().next()
                } else {
                    Some(ch)
                }
            }
            Self::Vni => {
                let i = VNI_SINGLE_BYTES.iter().position(|&b| b == byte)?;
                VNI_SINGLE_TEXT.chars().nth(i)
            }
        }
    }

    pub(super) fn vni_pair(first: u8, second: u8) -> Option<char> {
        let (base, uppercase) = match first {
            b'A' | b'E' | b'O' | b'U' | b'Y' => (first.to_ascii_lowercase(), true),
            b'a' | b'e' | b'o' | b'u' | b'y' | 0xf4 | 0xf6 => (first, false),
            0xd4 | 0xd6 => (first + 32, true),
            _ => return None,
        };
        let suffix = if uppercase {
            // VNI NFD-like suffixes use uppercase Latin-1 bytes on uppercase
            // vowels. A mismatched pair is not accepted as a different letter.
            if !(0xc0..=0xde).contains(&second) {
                return None;
            }
            second + 32
        } else {
            second
        };
        let plain = [0xf9, 0xf8, 0xfb, 0xf5, 0xef];
        let circumflex = [0xe2, 0xe1, 0xe0, 0xe5, 0xe3, 0xe4];
        let breve = [0xea, 0xe9, 0xe8, 0xfa, 0xfc, 0xeb];
        let (chars, idx) = if let Some(i) = plain.iter().position(|&value| value == suffix) {
            (
                match base {
                    b'a' => "áàảãạ",
                    b'e' => "éèẻẽẹ",
                    b'o' => "óòỏõọ",
                    b'u' => "úùủũụ",
                    b'y' if i < 4 => "ýỳỷỹ",
                    0xf4 => "ớờởỡợ",
                    0xf6 => "ứừửữự",
                    _ => return None,
                },
                i,
            )
        } else if let Some(i) = circumflex.iter().position(|&value| value == suffix) {
            (
                match base {
                    b'a' => "âấầẩẫậ",
                    b'e' => "êếềểễệ",
                    b'o' => "ôốồổỗộ",
                    _ => return None,
                },
                i,
            )
        } else if base == b'a' {
            ("ăắằẳẵặ", breve.iter().position(|&value| value == suffix)?)
        } else {
            return None;
        };
        let ch = chars.chars().nth(idx)?;
        if uppercase {
            ch.to_uppercase().next()
        } else {
            Some(ch)
        }
    }
}

const TCVN_BYTES: &[u8] = &[
    0xb5, 0xb8, 0xb6, 0xb7, 0xb9, 0xa8, 0xbb, 0xbe, 0xbc, 0xbd, 0xc6, 0xa9, 0xc7, 0xca,
    0xc8, 0xc9, 0xcb, 0xae, 0xcc, 0xd0, 0xce, 0xcf, 0xd1, 0xaa, 0xd2, 0xd5, 0xd3, 0xd4,
    0xd6, 0xd7, 0xdd, 0xd8, 0xdc, 0xde, 0xdf, 0xe3, 0xe1, 0xe2, 0xe4, 0xab, 0xe5, 0xe8,
    0xe6, 0xe7, 0xe9, 0xac, 0xea, 0xed, 0xeb, 0xec, 0xee, 0xef, 0xf3, 0xf1, 0xf2, 0xf4,
    0xad, 0xf5, 0xf8, 0xf6, 0xf7, 0xf9, 0xfa, 0xfd, 0xfb, 0xfc, 0xfe,
];
const TCVN_LOWER: &str = "àáảãạăằắẳẵặâầấẩẫậđèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵ";
const VNI_SINGLE_BYTES: &[u8] = &[
    0xd1, 0xf1, 0xd4, 0xf4, 0xd6, 0xf6, 0xcd, 0xed, 0xcc, 0xec, 0xc6, 0xe6, 0xd3, 0xf3,
    0xd2, 0xf2, 0xce, 0xee,
];
const VNI_SINGLE_TEXT: &str = "ĐđƠơƯưÍíÌìỈỉĨĩỊịỴỵ";

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn all_134_letters_in_each_encoding_match_the_independent_reference() {
        let known = include_str!("../tests/fixtures/legacy-byte-reference.tsv");
        let mut tcvn_checked = 0;
        let mut vni_checked = 0;
        for line in known.lines().filter(|line| !line.starts_with('#')) {
            let fields: Vec<_> = line.split('\t').collect();
            assert_eq!(fields.len(), 3);
            let ch = fields[0].chars().next().unwrap();
            let tcvn = u8::from_str_radix(fields[1], 16).unwrap();
            let vni = u16::from_str_radix(fields[2], 16).unwrap();
            assert_eq!(LegacyFont::Tcvn3 { uppercase_face: ch.is_uppercase() }.single(tcvn), Some(ch));
            if vni > 255 {
                assert_eq!(LegacyFont::vni_pair((vni >> 8) as u8, vni as u8), Some(ch));
            } else {
                assert_eq!(LegacyFont::Vni.single(vni as u8), Some(ch));
            }
            tcvn_checked += 1;
            vni_checked += 1;
        }
        assert_eq!((tcvn_checked, vni_checked), (134, 134));
        assert_eq!(LegacyFont::Tcvn3 { uppercase_face: false }.single(0xAD), Some('ư'));
        assert_eq!(LegacyFont::Tcvn3 { uppercase_face: false }.single(0xA1), Some('Ă'));
    }

    #[test]
    fn supported_names_exact_prefix_and_conservative_pairs() {
        assert_eq!(LegacyFont::identify("PREFIX+.VnTimeH,Bold"), Some(LegacyFont::Tcvn3{uppercase_face:true}));
        assert_eq!(LegacyFont::identify(".VnTime"), Some(LegacyFont::Tcvn3{uppercase_face:false}));
        assert_eq!(LegacyFont::identify("ABCDEZ+VNI-Times"), Some(LegacyFont::Vni));
        for name in ["Other-VNI-Times", ".Vn", "VNI-", "prefix+VNI-Times", "ABC+VNI-Times"]{
            assert_eq!(LegacyFont::identify(name), None);
        }
        assert_eq!(LegacyFont::vni_pair(b'E', 0xe1), None);
        assert_eq!(LegacyFont::vni_pair(b'i', 0xf9), None);
        assert_eq!(LegacyFont::vni_pair(b'y', 0xef), None);
        assert_eq!(LegacyFont::Vni.single(0xf9), None);
    }
}
