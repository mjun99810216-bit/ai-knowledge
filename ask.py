# os 读文件夹和环境变量，OpenAI 调用大模型
import os
from openai import OpenAI

# 从 .env 读密钥，和 test_ai.py 里一样
with open(".env", encoding="utf-8") as f:
    for line in f:
        if line.startswith("SCNET_API_KEY="):
            os.environ["SCNET_API_KEY"] = line.strip().split("=", 1)[1]

# 创建调用客户端：通用 Key + SCNet 地址
client = OpenAI(
    api_key=os.environ["SCNET_API_KEY"],
    base_url="https://api.scnet.cn/api/llm/v1",
)

def load_chunks():
    # 读 docs 里的资料，按空行切段，每段记出处
    chunks = []
    for name in os.listdir("docs"):
        if name.endswith(".txt") or name.endswith(".md"):
            with open(os.path.join("docs", name), encoding="utf-8") as f:
                text = f.read()
            for para in text.split("\n\n"):
                para = para.strip()
                if para:
                    chunks.append({"source": name, "text": para})
    return chunks

def score(question, text):
    # 问题拆成两字片段，数段落里命中几个
    pairs = {question[i:i+2] for i in range(len(question) - 1)}
    return sum(1 for p in pairs if p in text)

# 加载资料，让用户输入问题
chunks = load_chunks()
question = input("输入问题：")
# 按相关度排序，取前两段
ranked = sorted(chunks, key=lambda c: score(question, c["text"]), reverse=True)
top = ranked[:2]

# 如果最高分是 0，说明资料里完全没相关内容，不调用 AI，直接明说
if score(question, top[0]["text"]) == 0:
    print("资料里没有相关内容。")
else:
    # 把挑出的段落拼成资料文本，带上出处
    context = "\n\n".join(f"【出处:{c['source']}】{c['text']}" for c in top)
    # 发给 AI：规则写在 system 里，资料和问题写在 user 里
    response = client.chat.completions.create(
        model="GLM-5.3-Flash",  # 量包对应的模型
        messages=[
            {"role": "system", "content": "你是小店客服，只能根据下面提供的资料回答。资料里没有的，就说资料里没有，不要编造。回答最后标明出处文件名。"},
            {"role": "user", "content": f"资料：\n{context}\n\n问题：{question}"},
        ],
    )
    # 打印 AI 的回答
    print(response.choices[0].message.content)