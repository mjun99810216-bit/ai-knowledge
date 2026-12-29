# os 用来读取环境变量，也就是密钥存放的地方
import os
# OpenAI 是调用大模型的工具包，SCNet 兼容它的用法
from openai import OpenAI

# 打开 .env 文件，逐行找密钥那一行
with open(".env", encoding="utf-8") as f:
    for line in f:
        # 找到以 SCNET_API_KEY= 开头的那一行
        if line.startswith("SCNET_API_KEY="):
            # 取等号后面的部分，就是密钥本身，存进环境变量
            os.environ["SCNET_API_KEY"] = line.strip().split("=", 1)[1]

# 创建调用客户端：用哪个密钥、连哪个服务商的地址
client = OpenAI(
    api_key=os.environ["SCNET_API_KEY"],  # 从环境变量拿密钥，代码里不出现密钥
    base_url="https://api.scnet.cn/api/llm/v1",  # SCNet 的接口地址
)

# 发起一次对话请求
response = client.chat.completions.create(
    model="GLM-5.3-Flash",  # 用量包对应的模型，名字必须一字不差
    messages=[{"role": "user", "content": "用一句话介绍你自己"}],  # 我们问的话
)

# 从返回结果里取出 AI 回复的文字，打印出来
print(response.choices[0].message.content)