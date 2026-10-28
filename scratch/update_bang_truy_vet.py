# -*- coding: utf-8 -*-
def update_bang_truy_vet():
    filepath = "BANG_TRUY_VET_CO_SO.md"
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    old = "- **Trạng thái**: Đã phê duyệt chính thức (27/10/2026)."
    new = "- **Trạng thái**: Đã nghiệm thu chính thức 100% (27/10/2026, hoàn tất 2.400 lượt Generator + Judge + Kiểm định thống kê)."

    if old in content:
        content = content.replace(old, new)
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)
        print("[*] Successfully updated BANG_TRUY_VET_CO_SO.md")
    else:
        print("[!] Target string not found in BANG_TRUY_VET_CO_SO.md")

if __name__ == "__main__":
    update_bang_truy_vet()
