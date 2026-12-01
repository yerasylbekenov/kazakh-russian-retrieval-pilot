# Byte-preserving public release

The initial public commit a7b3b44f093a58f50cd9bb0fb8ee0b49d4edf650 normalized
CRLF text to LF through Git configuration, while manifests described original
bytes. Numerical values were unchanged, but hash checks failed. This corrected
release uses .gitattributes `* -text` and exact original bytes, with a freshly
generated public manifest. Use the corrected commit for byte-level reproduction.
Code is MIT; source/derived research data retain attributed CC BY4.0. Human
linguistic validation has not been performed. No Zenodo DOI is asserted here.
