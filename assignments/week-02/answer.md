# Week 2: When did the first railway in China begin operating?

## Question and answer

**Question:** When did the first railway in China begin operating?

**Answer:** **In 1876.** China's first operating railway was the **Woosung Railway** (吳淞鐵路, later 淞滬鐵路), a narrow-gauge line built by British interests between Shanghai and Wusong. Its first section, Shanghai–Jiangwan, opened at the end of June 1876; formal/public operation followed in early July. The exact day depends on what is counted: the opening of the first section, a formal ceremony, free trial trains, or regular paid passenger service. The year **1876** is consistent across the evidence. (This is different from the Tangxu Railway 唐胥鐵路, the first railway built by Chinese, which began in 1881.)

## Evidence 1: Contemporaneous U.S. diplomatic dispatch

- **Source:** *Papers Relating to the Foreign Relations of the United States, 1876*, No. 45: Mr. Seward to Mr. Fish, United States Legation, Peking, July 10, 1876.
  <https://history.state.gov/historicaldocuments/frus1876/d45>
- **Quote:** “The Woosung Railway was opened on the 30th ultimo, between Shanghai and Kungwang, the half-way station.” The letter also says: “On the 1st instant trains were run, upon which Chinese were given free passages.”
- **Why it supports the answer:** The letter is dated **10 July 1876**, so “the 30th ultimo” is **30 June 1876** and “the 1st instant” is **1 July 1876**. This is a primary, official diplomatic record written days after the event, and it forwards a contemporary newspaper account from the *North China Daily News*, Shanghai. It directly identifies the Woosung Railway and gives its opening date. It is stronger than a later website summary because it is contemporaneous official correspondence.
- **Limit:** It does not say when regular paid passenger service began; it distinguishes the opening (30 June) from the free trains (1 July). So it fixes 1876 and the opening of the first section, but not a single “operating” date for all purposes.
- Local excerpt: [sources/processed/frus1876_d45_excerpt.txt](../../projects/week-02/sources/processed/frus1876_d45_excerpt.txt)

## Evidence 2: OCRed scan of 《中國鐵道史》(1940)

- **Source:** 《中國鐵道史》 (Shanghai: 中華書局, 1940), Chapter 2, Section 2, book page 6 (PDF page 22). Scanned copy from the National Library of China via Wikimedia Commons:
  <https://commons.wikimedia.org/wiki/File:NLC416-17jh007718-103632_%E4%B8%AD%E5%9C%8B%E9%90%B5%E9%81%93%E5%8F%B2.pdf>
- **Local scan and OCR files:**
  - Original page scan (book p. 6): [sources/raw/zhongguo_tiedaoshi_1940_p006.png](../../projects/week-02/sources/raw/zhongguo_tiedaoshi_1940_p006.png)
  - Previous page with the year (book p. 5): [sources/raw/zhongguo_tiedaoshi_1940_p005.png](../../projects/week-02/sources/raw/zhongguo_tiedaoshi_1940_p005.png)
  - Raw DeepSeek OCR: [sources/processed/zhongguo_tiedaoshi_1940_p006_ocr_raw.txt](../../projects/week-02/sources/processed/zhongguo_tiedaoshi_1940_p006_ocr_raw.txt)
  - Raw PaddleOCR output: [sources/processed/zhongguo_tiedaoshi_1940_p006_paddleocr_raw.txt](../../projects/week-02/sources/processed/zhongguo_tiedaoshi_1940_p006_paddleocr_raw.txt)
  - OpenCode vision transcription: [sources/processed/zhongguo_tiedaoshi_1940_p006_opencode_vision.txt](../../projects/week-02/sources/processed/zhongguo_tiedaoshi_1940_p006_opencode_vision.txt)
  - Checked transcription: [sources/processed/zhongguo_tiedaoshi_1940_p006_ocr_checked.txt](../../projects/week-02/sources/processed/zhongguo_tiedaoshi_1940_p006_ocr_checked.txt)
- **Checked text:** “路工至四月底全綫告成，**七月一日舉行正式典禮，全線開始營業**。” On the previous page the book dates this construction to “光緒元年（西一八七五年）”, and page 6 begins “明年一月” and “至是年二月十四日”, so the July 1 in question is **1876**.
- **Why it supports the answer:** It is an independent Chinese-language railway history published by 中華書局 in 1940 and preserved as a National Library of China scan. Its details match the Woosung Railway: a 2 ft 6 in light railway from Shanghai/Jiangwan to Wusong, the engine *Pioneer* (引導者) making its first run on 14 February, and a fatal accident on 3 August. It therefore corroborates the 1876 date from a second, unrelated source.
- **Limit:** It is a secondary account written decades later, and it says “held a formal ceremony; the whole line began operating” on 1 July, whereas the contemporaneous dispatch says the opening was 30 June and free trains ran on 1 July. Modern Chinese accounts often give **3 July 1876** for formal passenger operation (for example, China Railway's reprint of *China Youth Daily*: <http://www.china-railway.com.cn/xwzx/mtjj/cyol/202106/t20210622_115529.html>). These differences reflect different definitions of “began operating”, not a different year.

## How I did the OCR: all three methods tested in order

The source PDF is a **582-page image-only scan** (its text layer is empty, length 0). For comparison, all three methods were run on the same page image: book page 6 (PDF page 22), rendered at 300 dpi grayscale.

1. **LLM API — DeepSeek vision API (first).** Using DeepSeek's official vision guide (<https://api-docs.deepseek.com/guides/vision/>), I sent the page image to model `deepseek-flash` as a base64 data URL. Prompt: “请逐字识别并转写这一页的全部中文文字，保留原有段落、标点与版面顺序。只输出识别出的文字，不要解释或总结。” The output is saved as [zhongguo_tiedaoshi_1940_p006_ocr_raw.txt](../../projects/week-02/sources/processed/zhongguo_tiedaoshi_1940_p006_ocr_raw.txt). Most of the page was read, but the key phrase was wrong: it gave “舉行正式**通車**” instead of “舉行正式**典禮**”, and it omitted the sentence “至是月二十日，即行鋪軌打釘之禮，其第一鐵釘即由瑪禮遜夫人打入。” Because the result needed improvement, I tried the second method.
2. **PaddleOCR API (second).** I used the official PaddleOCR online service (model **PaddleOCR-VL-1.8**, via the AI Studio PaddleOCR page's guest quota; backend `/paddlex/v3/ocr/tasks`). Raw result: [zhongguo_tiedaoshi_1940_p006_paddleocr_raw.txt](../../projects/week-02/sources/processed/zhongguo_tiedaoshi_1940_p006_paddleocr_raw.txt), metadata: [paddleocr_p006_meta.txt](../../projects/week-02/sources/processed/paddleocr_p006_meta.txt). PaddleOCR read the key sentence correctly — “七月一日舉行正式典禮，全線開始營業” — and also correctly included the “打釘之禮” sentence that DeepSeek missed. It still had character errors elsewhere, e.g. “築**溝**工事” (should be 築基工事), “**掛**小機關車” (should be 購小機關車), “嗚嗚” (should be 喧鳴), “馮**竣**光” (should be 馮焌光), “沈葆**禎**” (should be 沈葆楨).
3. **OpenCode's own vision capabilities (last resort).** I used the `read` tool on the original page and on enlarged left/right and column crops, then transcribed the column text. Output: [zhongguo_tiedaoshi_1940_p006_opencode_vision.txt](../../projects/week-02/sources/processed/zhongguo_tiedaoshi_1940_p006_opencode_vision.txt). Vision reading got the key sentence (“七月一日舉行正式典禮，全線開始營業”), the “打釘之禮” sentence, and difficult names such as 馮焌光、沈葆楨、喧鳴 correct.
4. **Comparison and final check.** DeepSeek had the crucial error; PaddleOCR and OpenCode vision both read the key sentence correctly, with PaddleOCR better on layout/line structure and vision better on rare characters when zoomed. I checked all outputs against the original image and saved the final corrected transcription as [zhongguo_tiedaoshi_1940_p006_ocr_checked.txt](../../projects/week-02/sources/processed/zhongguo_tiedaoshi_1940_p006_ocr_checked.txt). Useful tricks/problems: vertical right-to-left Traditional Chinese is harder than horizontal text; 300 dpi rendering and zoomed crops help; PaddleOCR's guest service is free but rate-limited; and API credentials were read locally and never written into the repository. Scripts: [code/ocr_deepseek.py](../../projects/week-02/code/ocr_deepseek.py) and [code/render_pdf_pages.py](../../projects/week-02/code/render_pdf_pages.py).

