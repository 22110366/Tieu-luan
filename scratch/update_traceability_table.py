import sys

def main():
    path = r"c:\ncTLCN\BANG_TRUY_VET_CO_SO.md"
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    dong31_marker = "- **Trạng thái**: CHÍNH THỨC DỪNG, không triển khai (Quyết định ngày 27/10/2026)."
    summary_marker = "## 2. Tổng kết tiến độ hoàn thiện cơ sở học thuật"

    dong32_33_text = """

### Dòng 32. Thuyết Hệ thống Học tập Bổ sung (Complementary Learning Systems - CLS Theory)
- **Quyết định thiết kế**: Phân tách kiến trúc bộ nhớ tác tử thành hai hệ thống song song: Episodic Memory (học nhanh, mã hóa chi tiết sự kiện rời rạc, chống can nhiễu) và Semantic Memory (học chậm, củng cố tri thức tổng quát, tóm tắt cô đọng) để giải quyết mâu thuẫn Stability-Plasticity Dilemma.
- **Nguồn cơ sở học thuật (Paper / DOI)**:
  1. *McClelland, J. L., McNaughton, B. L., & O'Reilly, R. C. (1995)*: "Why there are complementary learning systems in the hippocampus and neocortex: Insights from the successes and failures of connectionist models of learning and memory", *Psychological Review*, 102(3), pp. 419–457, **DOI: 10.1037/0033-295X.102.3.419**.
  2. *O'Reilly, R. C., Bhattacharyya, R., Howard, M. D., & Ketz, N. (2011)*: "Complementary Learning Systems", *Cognitive Science*, 35(5), pp. 904–928, **DOI: 10.1111/j.1551-6709.2011.01214.x**.
- **File gốc trên đĩa**: `Cognitive Science - 2011 - O’Reilly - Complementary Learning Systems.pdf` (20 trang) và bản trích xuất `.md`.
- **Trạng thái**: Đã đọc toàn văn.
- **Mức liên quan**: Kế thừa lý thuyết nhận thức và sinh học thần kinh nền tảng.
- **Phần của riêng mình**: Ánh xạ từ cấu trúc sinh học não bộ (Hải mã - Vỏ não mới) sang hạ tầng phần mềm AI Agent gồm kho vector Episodic (ChromaDB/FAISS) và kho tóm tắt Semantic định kỳ.

### Dòng 33. Hiện tượng suy thoái chú ý trong ngữ cảnh dài ("Lost in the Middle")
- **Quyết định thiết kế**: Căn cứ khoa học bác bỏ giả định "cửa sổ ngữ cảnh dài của LLM có thể thay thế bộ nhớ ngoài"; làm cơ sở lý luận biện minh cho sự sụp đổ của Baseline C1 Full-Context (chỉ đạt 4.25% QA Acc trên bài toán haystack đa phiên Lát cắt 2).
- **Nguồn cơ sở học thuật (Paper / arXiv)**:
  - *Nelson F. Liu, Kevin Lin, John Hewitt, Ashwin Paranjape, Michele Bevilacqua, Fabio Petroni, Percy Liang (Stanford University, UC Berkeley, Samaya AI)*: "Lost in the Middle: How Language Models Use Long Contexts", *Transactions of the Association for Computational Linguistics (TACL 2024)*, **arXiv:2307.03172**.
- **File gốc trên đĩa**: `Lost_in_the_Middle_2307.03172.pdf` (18 trang, đã tải và xác minh toàn văn ngày 28/10/2026).
- **Trạng thái**: Đã đọc toàn văn.
- **Mức liên quan**: Cơ sở lý luận giải thích hiện tượng suy thoái hiệu năng khi nhồi context dài và cơ sở biện minh cho sự tất yếu của cơ chế Retrieval Gating.
"""

    if dong31_marker in content and summary_marker in content:
        parts = content.split(summary_marker)
        first_part = parts[0].rstrip()
        # insert before the --- before Section 2
        if first_part.endswith("---"):
            first_part = first_part[:-3].rstrip()
        new_first_part = first_part + dong32_33_text + "\n---\n\n"
        
        # update summary section: 31 -> 33, 23 -> 25, 22/31 -> 24/33
        second_part = parts[1]
        second_part = second_part.replace("Hiện có 31 dòng truy vết", "Hiện có 33 dòng truy vết")
        second_part = second_part.replace("23 tài liệu nghiên cứu đã đọc toàn văn", "25 tài liệu nghiên cứu đã đọc toàn văn")
        second_part = second_part.replace("22/31 dòng", "24/33 dòng")
        second_part = second_part.replace("9/31 dòng", "9/33 dòng")
        second_part = second_part.replace("4/31 dòng", "4/33 dòng")

        new_content = new_first_part + summary_marker + second_part
        with open(path, "w", encoding="utf-8") as f:
            f.write(new_content)
        print("Updated BANG_TRUY_VET_CO_SO.md successfully!")
    else:
        print("Error: markers not found!")

if __name__ == "__main__":
    main()

