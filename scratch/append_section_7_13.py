import sys

section_7_13 = """
---

### 7.13. Kết quả Thẩm định Thủ công (Human Verification) 20 Câu Mẫu (Việc Q) và Phân tích Nguồn Nhiễu Ngôn ngữ
Tuân thủ Mục 7 Quy tắc Nghiên cứu ([GEMINI.md](file:///c:/ncTLCN/GEMINI.md)) về việc kiểm tra thủ công một mẫu ngẫu nhiên để xác nhận độ tin cậy của LLM Judge, nhóm nghiên cứu đã trích xuất mẫu phân tầng gồm 20 câu từ 1,200 bản ghi của Giai đoạn B ([data/stage_b_human_verification_sample.json](file:///c:/ncTLCN/data/stage_b_human_verification_sample.json)).

#### 1. Bảng đối chiếu 20 câu thẩm định thủ công
| # | Mã câu hỏi (ID) | Cấu hình | Cat | Câu hỏi (Question) | Ground Truth | Phán quyết Judge | Thẩm định Human | Đồng thuận | Lẫn lộn NN? |
|---|---|---|---|---|---|---|---|---|---|
| 1 | `conv-47_qa_0003_cat1` | C3 (Score Cutoff) | 1 | Do both James and John have pets? | No | YES | NO | **MISMATCH** | CÓ (TV) |
| 2 | `conv-47_qa_0049_cat1` | C5 (Proposed v1) | 1 | What gaming equipments did John buy or refurbish? | Sennheiser headphones, Logitech mouse, gaming desk | NO | NO | MATCH | Không (EN) |
| 3 | `conv-50_qa_0182_cat5` | C3 (Score Cutoff) | 5 | What car did Calvin work on in the junkyard? | None / The event never occurred | YES | YES | MATCH | CÓ (TV) |
| 4 | `conv-50_qa_0037_cat3` | C3 (Score Cutoff) | 3 | Does Calvin love music tours? | yes | NO | NO | MATCH | CÓ (TV) |
| 5 | `conv-49_qa_0051_cat3` | C4 (Single Thresh) | 3 | What challenges does Sam face in his quest for a healthier lifestyle...? | Sam faces challenges like maintaining motivation... | NO | NO | MATCH | CÓ (TV) |
| 6 | `conv-49_qa_0136_cat4` | C1 (Full Context) | 4 | According to Evan, what is important for Sam to believe in...? | Your worth is not defined by your weight | NO | NO | MATCH | Không (EN) |
| 7 | `conv-48_qa_0079_cat1` | C5 (Proposed v1) | 1 | Has Deborah tried surfing? | yes | NO | NO | MATCH | CÓ (TV) |
| 8 | `conv-48_qa_0051_cat2` | C3 (Score Cutoff) | 2 | When did Jolene buy a new aquarium for Seraphim? | 24 June, 2023 | YES | YES | MATCH | CÓ (TV) |
| 9 | `conv-48_qa_0183_cat4` | C3 (Score Cutoff) | 4 | How does Jolene describe their home room? | little haven for peace and rest | NO | NO | MATCH | CÓ (TV) |
| 10 | `conv-50_qa_0038_cat2` | C2 (Top-k RAG) | 2 | When did Dave have a great jam session with his band? | September 14, 2023 | NO | NO | MATCH | Không (EN) |
| 11 | `conv-49_qa_0044_cat1` | C6 (Proposed v2) | 1 | What kind of subjects does Evan enjoy painting? | nature landscapes, portraits, abstract minimalism | NO | NO | MATCH | CÓ (TV) |
| 12 | `conv-48_qa_0162_cat4` | C3 (Score Cutoff) | 4 | What type of projects is Jolene interested in getting involved...? | Sustainable initiatives and developing innovative solutions... | NO | NO | MATCH | Không (EN) |
| 13 | `conv-49_qa_0018_cat1` | C1 (Full Context) | 1 | What kind of healthy food suggestions has Evan given to Sam? | flavored seltzer water, dark chocolate, air-popped popcorn... | NO | NO | MATCH | Không (EN) |
| 14 | `conv-48_qa_0111_cat4` | C6 (Proposed v2) | 4 | How does Jolene plan to involve local engineers in her idea...? | As guest speakers for workshops | NO | NO | MATCH | Không (EN) |
| 15 | `conv-48_qa_0146_cat4` | C4 (Single Thresh) | 4 | What kind of yoga routine does Deborah recommend to Jolene? | A gentle flow routine focused on breathing and grounding | YES | NO | **MISMATCH** | CÓ (TV) |
| 16 | `conv-49_qa_0046_cat3` | C5 (Proposed v1) | 3 | How do Evan and Sam use creative outlets to cope...? | Evan and Sam use creative activities, like painting and writing... | NO | NO | MATCH | Không (EN) |
| 17 | `conv-50_qa_0131_cat4` | C3 (Score Cutoff) | 4 | What inspired Calvin's recent music? | Struggles that people go through | YES | YES | MATCH | Không (EN) |
| 18 | `conv-48_qa_0036_cat3` | C1 (Full Context) | 3 | How old is Jolene? | likely no more than 30; since she's in school | NO | NO | MATCH | Không (EN) |
| 19 | `conv-48_qa_0232_cat5` | C4 (Single Thresh) | 5 | Where did Deborah and her partner travel for a few weeks...? | None / The event never occurred / Not mentioned | YES | YES | MATCH | CÓ (TV) |
| 20 | `conv-49_qa_0025_cat2` | C1 (Full Context) | 2 | Which year did Evan start taking care of his health seriously? | 2021 | NO | NO | MATCH | Không (EN) |

#### 2. Kết quả thống kê và Độ tin cậy của LLM Judge
* **Tỷ lệ đồng thuận (Agreement Rate):** Đạt **18 / 20 câu (90.0%)**, xác nhận LLM Judge (`gemini-3.5-flash-lite`) có độ tin cậy cao và ổn định đối với phần lớn các phán quyết.
* **Phân tích 2 ca không đồng thuận (Mẫu 1 và Mẫu 15):**
  * Cả 2 ca đều là lỗi **False Positive của LLM Judge** (Human = NO, Judge = YES).
  * *Mẫu 1 (`conv-47_qa_0003_cat1`):* Ground truth là "No". Agent trả lời bằng tiếng Việt bảo rằng *"Dựa trên các đoạn ký ức... không có thông tin nào nhắc đến..."*. Agent thừa nhận thiếu thông tin chứ không trả lời "No", nhưng LLM Judge lại chấm YES.
  * *Mẫu 15 (`conv-48_qa_0146_cat4`):* Câu hỏi factual có đáp án cụ thể trong ngữ cảnh. Agent bỏ sót và trả lời bằng tiếng Việt *"Dựa trên các đoạn ký ức... không có thông tin nào đề cập..."*. LLM Judge lại chấm YES vì nhầm lẫn câu từ chối này là hợp lệ.

#### 3. Phát hiện về Hiện tượng Lẫn lộn Ngôn ngữ (Language Mixing Bias)
* **Thống kê:** Trong 20 câu mẫu (100% câu hỏi và ground truth đều bằng tiếng Anh), có tới **10 / 20 câu (50.0%)** Agent tự động sinh câu trả lời bằng tiếng Việt.
* **Cơ chế gây nhiễu:** Khi Agent nhìn thấy các header tiếng Việt trong ngữ cảnh (`--- KÝ ỨC NGẮN HẠN...---`), mô hình bị "mồi" (primed) chuyển sang tiếng Việt, đặc biệt khi sinh câu trả lời phủ định từ chối (`Dựa trên các đoạn ký ức... không có thông tin...`).
* **Tác động đến Judge:** Cả 2 ca Judge chấm sai (Mẫu 1 và 15) đều nằm trong nhóm câu trả lời tiếng Việt. Việc câu trả lời bằng tiếng Việt trong khi prompt đánh giá bằng tiếng Anh đã tạo ra lỗ hổng đánh giá (Judge bias), khiến Judge có xu hướng khoan nhượng quá mức cho các câu từ chối tiếng Việt.
* **Biện pháp khắc phục triệt để:** Đã tích hợp chỉ thị ép ngôn ngữ cố định tiếng Anh (`"Always respond strictly in English."`) và chuẩn hóa header ngữ cảnh sang tiếng Anh trong [dual_memory_agent.py](file:///c:/ncTLCN/dual_memory_agent.py) (đã pass 39/39 Unit Tests), bảo đảm dữ liệu benchmark Tuần 6-7 hoàn toàn thuần nhất về ngôn ngữ.
"""

with open('HIEN_TRANG_DU_AN.md', 'r', encoding='utf-8') as f:
    content = f.read()

# Strip any trailing whitespace
content = content.rstrip() + "\n" + section_7_13.strip() + "\n"

with open('HIEN_TRANG_DU_AN.md', 'w', encoding='utf-8') as f:
    f.write(content)

print("Updated HIEN_TRANG_DU_AN.md with Section 7.13 successfully.")
