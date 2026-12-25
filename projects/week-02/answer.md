# Week 2: a historical question, two sources, and OCR

## Question

When did the first railway in China begin operating?

## Answer

**In 1876.** China's first operating railway was the **Woosung Railway** (吳淞鐵路, later 淞滬鐵路), a narrow-gauge line built by British interests between Shanghai and Wusong. Its first section, Shanghai–Jiangwan, opened at the end of June 1876; formal/public operation followed in early July. The exact day depends on what is counted: the opening of the first section, a formal ceremony, free trial trains, or regular paid passenger service. The year **1876** is consistent across the evidence. (This is different from the Tangxu Railway 唐胥鐵路, the first railway built by Chinese, which began in 1881.)

## Evidence 1: Contemporaneous U.S. diplomatic dispatch

- **Source:** *Papers Relating to the Foreign Relations of the United States, 1876*, No. 45: Mr. Seward to Mr. Fish, United States Legation, Peking, July 10, 1876.
  <https://history.state.gov/historicaldocuments/frus1876/d45>
- **Quote:** “The Woosung Railway was opened on the 30th ultimo, between Shanghai and Kungwang, the half-way station.” The letter also says: “On the 1st instant trains were run, upon which Chinese were given free passages.”
- **Why it supports the answer:** The letter is dated **10 July 1876**, so “the 30th ultimo” is **30 June 1876** and “the 1st instant” is **1 July 1876**. This is a primary, official diplomatic record written days after the event, and it forwards a contemporary newspaper account from the *North China Daily News*, Shanghai. It directly identifies the Woosung Railway and gives its opening date. It is stronger than a later website summary because it is contemporaneous official correspondence.
- **Limit:** It does not say when regular paid passenger service began; it distinguishes the opening (30 June) from the free trains (1 July). So it fixes 1876 and the opening of the first section, but not a single “operating” date for all purposes.
- Local excerpt: [sources/processed/frus1876_d45_excerpt.txt](sources/processed/frus1876_d45_excerpt.txt)

## Evidence 2: OCRed scan of 《中國鐵道史》(1940)

- **Source:** 《中國鐵道史》 (Shanghai: 中華書局, 1940), Chapter 2, Section 2, book page 6 (PDF page 22). Scanned copy from the National Library of China via Wikimedia Commons:
  <https://commons.wikimedia.org/wiki/File:NLC416-17jh007718-103632_%E4%B8%AD%E5%9C%8B%E9%90%B5%E9%81%93%E5%8F%B2.pdf>
- **Local scan and OCR files:**
  - Original page scan (book p. 6): [sources/raw/zhongguo_tiedaoshi_1940_p006.png](sources/raw/zhongguo_tiedaoshi_1940_p006.png)
  - Previous page with the year (book p. 5): [sources/raw/zhongguo_tiedaoshi_1940_p005.png](sources/raw/zhongguo_tiedaoshi_1940_p005.png)
  - Raw DeepSeek OCR: [sources/processed/zhongguo_tiedaoshi_1940_p006_ocr_raw.txt](sources/processed/zhongguo_tiedaoshi_1940_p006_ocr_raw.txt)
  - Checked transcription: [sources/processed/zhongguo_tiedaoshi_1940_p006_ocr_checked.txt](sources/processed/zhongguo_tiedaoshi_1940_p006_ocr_checked.txt)
- **Checked text:** “路工至四月底全綫告成，**七月一日舉行正式典禮，全線開始營業**。” On the previous page the book dates this construction to “光緒元年（西一八七五年）”, and page 6 begins “明年一月” and “至是年二月十四日”, so the July 1 in question is **1876**.
- **Why it supports the answer:** It is an independent Chinese-language railway history published by 中華書局 in 1940 and preserved as a National Library of China scan. Its details match the Woosung Railway: a 2 ft 6 in light railway from Shanghai/Jiangwan to Wusong, the engine *Pioneer* (引導者) making its first run on 14 February, and a fatal accident on 3 August. It therefore corroborates the 1876 date from a second, unrelated source.
- **Limit:** It is a secondary account written decades later, and it says “held a formal ceremony; the whole line began operating” on 1 July, whereas the contemporaneous dispatch says the opening was 30 June and free trains ran on 1 July. Modern Chinese accounts often give **3 July 1876** for formal passenger operation (for example, China Railway's reprint of *China Youth Daily*: <http://www.china-railway.com.cn/xwzx/mtjj/cyol/202106/t20210622_115529.html>). These differences reflect different definitions of “began operating”, not a different year.

## How I did the OCR

1. The source PDF is a **582-page image-only scan** (its text layer is empty, length 0). I rendered page 22 (book page 6) from the PDF at 300 dpi grayscale and sent that page image to the **DeepSeek vision API** first, following DeepSeek's official vision guide (<https://api-docs.deepseek.com/guides/vision/>), using model `deepseek-flash` with the image as a base64 data URL. Prompt: “请逐字识别并转写这一页的全部中文文字，保留原有段落、标点与版面顺序。只输出识别出的文字，不要解释或总结。”
2. I compared the OCR against the original page image. The important correction: DeepSeek read “舉行正式**通車**”, but the scan actually says “舉行正式**典禮**”; I corrected that and minor punctuation in the checked transcription. The raw OCR is kept separately so the correction is visible.
3. The result for the key page was clear and usable after checking, so I did **not** need the fallback PaddleOCR API or OpenCode vision.
4. Problems/tricks: the page is vertical, right-to-left Traditional Chinese, and the model occasionally duplicated or skipped text on denser pages (pages 5 and 7 were worse than page 6). Rendering at 300 dpi and keeping temperature at 0 helped; the API key was read from the local credential store/environment and was never written into the repository. Scripts used: [code/ocr_deepseek.py](code/ocr_deepseek.py) and [code/render_pdf_pages.py](code/render_pdf_pages.py).
