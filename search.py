# os 用来列出文件夹里的文件、拼文件路径
import os

def load_chunks():
    # chunks 存切好的所有段落
    chunks = []
    # 遍历 docs 文件夹里的每个文件
    for name in os.listdir("docs"):
        # 只处理 txt 和 md 两种资料文件
        if name.endswith(".txt") or name.endswith(".md"):
            # 打开文件读出全部文字，utf-8 是中文编码
            with open(os.path.join("docs", name), encoding="utf-8") as f:
                text = f.read()
            # 按空行切成段落，空行就是段落之间的分界
            for para in text.split("\n\n"):
                para = para.strip()  # 去掉段落首尾的空白
                if para:  # 空段落跳过
                    # 每段记下出处文件名和正文，以后回答要标出处
                    chunks.append({"source": name, "text": para})
    return chunks

def score(question, text):
    # 把问题拆成连续两个字的小片段，比如"周日开门"拆成 周日、日开、开门
    pairs = {question[i:i+2] for i in range(len(question) - 1)}
    # 数有多少个片段在段落里出现，命中越多说明越相关
    return sum(1 for p in pairs if p in text)

# 加载并切分全部资料
chunks = load_chunks()
print("共切出", len(chunks), "段")
# 让用户在终端输入问题
question = input("输入问题：")
# 按得分从高到低给段落排序
ranked = sorted(chunks, key=lambda c: score(question, c["text"]), reverse=True)
# 打印得分最高的前两段
for c in ranked[:2]:
    print("---- 出处:", c["source"], "得分:", score(question, c["text"]))
    print(c["text"][:120])  # 只打印前120字，够看清是哪段