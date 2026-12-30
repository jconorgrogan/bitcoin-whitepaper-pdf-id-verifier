# Bitcoin Whitepaper PDF Verifier

When OpenOffice.org 2.4 exported each Bitcoin whitepaper PDF, it left a hidden 32-character digital fingerprint. We recovered temporary file paths and export times that reproduce the fingerprints of all three original editions exactly. You can [verify every bit offline](#verify-it-yourself-in-10-seconds) in under a second.

## Why people cared

Could the fingerprints reveal Satoshi Nakamoto's Windows account name? The default Windows XP folder for temporary files included the username. **All three matching paths use `d:\tmp` and reveal no username.**

```text
Windows XP default    C:\Documents and Settings\<YOUR_USERNAME>\Local Settings\Temp\...
All three matches     d:\tmp\...
```

OpenOffice.org 2.4 on Windows used a calculation called MD5 to combine three pieces of information into one fingerprint (the PDF's `/ID`).

1. **When** it exported the PDF, down to the millisecond.
2. **Where** it saved a temporary copy, including the folder and filename.
3. **Document details** such as the software name and creation date, also called metadata.

The PDFs record whole seconds but omit the milliseconds and temporary paths. If the exports had used the Windows XP default, recovering those paths could have exposed Satoshi's username.

## What we recovered

| Edition | Date | Recovered temporary file path | Match status |
| --- | --- | --- | --- |
| Draft (`oct03`) | October 3, 2008 | `file:///d:/tmp/svi9d.tmp/svial.tmp` | Exact 128-bit match |
| Court copy, Exhibit NB1 (`nov11`) | November 11, 2008 | `file:///d:/tmp/svnpe.tmp/sv55.tmp` | Exact 128-bit match |
| `bitcoin.pdf` (`mar24`) | March 24, 2009 | `file:///d:/tmp/sv32m.tmp/sv33g.tmp` | Exact 128-bit match |

## Verify It Yourself in 10 Seconds

With Git and Python 3.9+ installed, paste this into a terminal to download the files and check all three fingerprints bit for bit.

```sh
git clone https://github.com/jconorgrogan/bitcoin-whitepaper-pdf-id-verifier.git && cd bitcoin-whitepaper-pdf-id-verifier && python3 verify.py
```

**Look for `3/3 IDs, 384/384 bits verified` on the last line.** After the download, [the verifier](verify.py) typically runs in under a second. It makes zero internet requests and needs no third-party packages or OpenOffice installation.

To check your own copy, put your downloaded `bitcoin.pdf` in a folder and replace `/path/to/your/pdfs` below with that folder's path. You can check just that file. A match gives `1/1 IDs, 128/128 bits verified`.

| Command | What it checks |
| --- | --- |
| `python3 verify.py` | All three PDFs in `pdfs/` next to the script. All three are required, even when you run the script from elsewhere. |
| `python3 verify.py --pdf-dir /path/to/your/pdfs` | One or more PDFs in your folder. Use the exact filenames in the technical table below. Every recognized file present must pass. |
| `python3 verify.py --no-pdfs` | The calculation alone, using the built-in metadata and identifiers. This mode never reads a PDF. |

The program exits with status 0 on success. A failed check or a folder with no recognized filenames returns a nonzero status.

To check the three bundled files separately against the [SHA-256 manifest](pdfs/SHA256SUMS.txt), run this from the repository root.

```sh
(cd pdfs && shasum -a 256 -c SHA256SUMS.txt)
```

The manifest lists bare filenames, so `shasum -a 256 -c pdfs/SHA256SUMS.txt` from the root would look for the PDFs in the wrong directory.

## What This Proves

- For each reference PDF, the listed inputs reproduce every bit of its 128-bit (16-byte) identifier. The verifier checks both copies stored in the PDF and counts the identifier once. The file hashes and internal checksums also match.
- All three matching URLs share `d:\tmp` and expose no account name. None of the three `/Info` dictionaries has an `/Author` field.
- Nicholas Bohm's COPA Exhibit NB1 passes the same checks and fits the same export pattern as the October draft and March edition. All three are consistent with a common export configuration.

## What This Does Not Prove

- **Authorship or provenance.** A PDF identifier carries no signature. The 384 bits count three comparisons. They give no probability of authorship and cannot authenticate the chain of custody of Exhibit NB1. A match also cannot prove that only one set of inputs could produce that fingerprint.
- **A single device.** A Windows XP ACPI multiprocessor HAL is one possible explanation for the timing. The observations cannot establish that the exports came from the same physical device, identify an operating system or HAL, prove a dual-core CPU, or distinguish bare metal from a virtual machine.
- **Intent.** A developer following Unix-on-Windows conventions might use `d:\tmp`. Someone deliberately isolating temporary files for operational security might choose the same path. The drive letter reveals neither the storage medium nor the reason for the choice.

## Technical Deep Dive (For Cryptographers and Developers)

A *preimage* is an input that produces a given hash. The verifier takes three fixed preimages, hashes each with two MD5 implementations and compares both results with the corresponding PDF trailer.

### Verification results

The first two columns identify the files and their stored dates. The URL and fractional time come from the fixed examples. The last column shows the value shared by the raw identifier and both computed digests.

| File and size in bytes | SHA-256 and literal `/CreationDate` | `m_aContext.URL` and `TimeValue` (UTC seconds, nanoseconds) | Base-26 slots (directory → file), k | 64 Hz tick → ms | Raw `/ID` = MD5 |
| --- | --- | --- | --- | --- | --- |
| [2008-10-03-nakamoto-bitcoindraft.pdf](pdfs/2008-10-03-nakamoto-bitcoindraft.pdf)<br>183,697 | `427c63b364c6db914cf23072a09ffd53ee078397b7c6ab2d604e12865a982faa`<br>`D:20081003134958-07'00'` | `file:///d:/tmp/svi9d.tmp/svial.tmp`<br>`(1223066998, 140000000)` | 12415 → 12449<br>34 | 9 → 140 | `BBD1C86BA0031ECDEFBD1FEDE45329B2` |
| [bitcoin-nb1.pdf](pdfs/bitcoin-nb1.pdf)<br>184,366 | `e6cc7c952c688b234f9872c3e2f50060ae6556fd27925cba503c6460048e50a9`<br>`D:20081111080034-08'00'` | `file:///d:/tmp/svnpe.tmp/sv55.tmp`<br>`(1226419234, 828000000)` | 16212 → 135<br>1499 | 53 → 828 | `693BFE527899A65C197B4CD42561A6C4` |
| [bitcoin.pdf](pdfs/bitcoin.pdf)<br>184,292 | `b1674191a88ec5cdd733e4240a81803105dc412d6c6708d53ab94fc248f4f553`<br>`D:20090324113315-06'00'` | `file:///d:/tmp/sv32m.tmp/sv33g.tmp`<br>`(1237915995, 203000000)` | 2102 → 2122<br>20 | 13 → 203 | `CA1B0A44BD542453BEF918FFCD46DC04` |

### Three different checks

1. **Whole file.** SHA-256 covers every byte, including the trailer. The verifier checks file size and hash before parsing. It only supports these three exact PDF revisions.
2. **Document checksum.** OpenOffice's `/DocChecksum` covers every byte before the final `trailer` keyword. Both MD5 implementations check this separate value.
3. **Document identifier.** The verifier follows the cross-reference table to the trailer's `/Info` object. It decodes the text, preserves the exact date string and checks both entries in the `/ID` array against the example and the computed digests.

| Edition | Bytes before `trailer` | Stored and recomputed `/DocChecksum` | ID input bytes |
| --- | ---: | --- | ---: |
| `oct03` | 183,502 | `94B5A950BE82F71A76361664D9DA141F` | 203 |
| `nov11` | 184,171 | `34F0F5B5B6D9FFA3BECB3A3AABF39B1D` | 201 |
| `mar24` | 184,097 | `6F72EA7514DFAD23FABCC7A550021AF7` | 203 |

### How OpenOffice.org 2.4 constructed these IDs

In `pdfwriter_impl.cxx`, `PDFWriterImpl::setDocInfo` passes three consecutive byte sequences to a single MD5 context. The Win32 representation matters.

1. **Time.** In `w32_time.c`, `osl_getSystemTime` converts the UTC system clock to elapsed time since January 1, 1970. The eight bytes of `TimeValue` hold two unsigned 32-bit little-endian integers, seconds followed by nanoseconds. The verifier converts the offset in each PDF date to UTC and checks the whole seconds. The PDF date omits the fractional part.
2. **URL.** The writer appends the temporary URL as UTF-16LE without a byte order mark or terminating zero. The path identifies an intermediate file. The public filename plays no role in this step.
3. **Metadata.** The writer visits Title, Author, Subject, Keywords, Creator and Producer in order, skipping empty fields. These dictionaries contain only `Writer` and `OpenOffice.org 2.4` among those fields. For each, `appendUnicodeTextString` emits the ASCII characters `FEFF` followed by uppercase hexadecimal digits encoding the UTF-16BE text. The literal ASCII date, including `D:` and the offset punctuation, follows immediately. The writer includes no PDF delimiters.

The streaming Python port follows the little-endian routines in `sal/rtl/source/digest.c` used by `sal3.dll`. The historical finalizer adds an extra block when the message length modulo 64 is 52 through 55 ([tdf#114939](https://bugs.documentfoundation.org/show_bug.cgi?id=114939)). Every run tests lengths 0 through 139, including split updates, with both the historical and standard padding rules. The ID inputs have remainders 11, 9 and 11, so both implementations agree with RFC 1321 for all three.

### Reading the slots and clock values

In `tempfile.cxx`, `CreateTempName_Impl` uses radix 26 with digits `0-9` and `a-p`. The verifier decodes each token between `sv` and `.tmp`. The distance `k = (file - directory) mod 17576` wraps in NB1, where `135 - 16212 + 17576 = 1499`. This distance alone gives no elapsed time.

At 64 Hz, a tick lasts 15.625 ms. With tick zero at the start of a second, truncating `1000 × tick / 64` to whole milliseconds gives 140, 828 and 203 ms for the three listed ticks. This calculation checks compatibility with a clock model. It does not measure the original clock.

## Donations

If you found this research useful, Bitcoin donations are welcome:

`bc1qev5sndfeucetuekdnld5luske42k0jdq09h2qr`

## License

The [MIT license](LICENSE) covers the verifier and its documentation. The original whitepapers are included as reference files and retain their existing rights.
