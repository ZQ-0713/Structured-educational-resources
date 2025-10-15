# -*- coding: utf-8 -*-
import re
import chromadb
import uuid
import dashscope
from chromadb.utils import embedding_functions
from dashscope import Generation
from openai import OpenAI
import sentence_transformers



# 配置API密钥
dashscope.api_key =
BASE_URL =


# ================== 数据预处理 ==================
def load_and_clean_text(file_path):
    """加载并清洗中文文本"""
    with open(file_path, 'r', encoding='utf-8') as f:
        text = f.read()

    # 保留中文字符、数字、常用标点和换行符
    allowed_chars = r'\u4e00-\u9fa5a-zA-Z0-9\s，。！？、；：“”‘’（）《》【】—…－-～・・・・'
    cleaned_text = re.sub(f'[^{allowed_chars}]', '', text)
    return cleaned_text


def split_chinese_text(text, merge_count=3):
    """切分中文文本为段落块"""
    # 按段落分割（两个换行符）
    paragraphs = [p.strip() for p in text.split('\n\n') if p.strip()]

    chunks = []
    for para in paragraphs:
        # 按句子分割（中文句末标点）
        sentences = re.split(r'([。！？…])', para)
        sentences = [s.strip() for s in sentences if s.strip()]

        # 合并句子
        combined = []
        for i in range(0, len(sentences) - 1, 2):
            combined.append(sentences[i] + sentences[i + 1])
        if len(sentences) % 2 == 1:
            combined.append(sentences[-1])

        # 按merge_count合并为块
        chunks.extend([''.join(combined[i:i + merge_count]) for i in range(0, len(combined), merge_count)])
    return chunks


# ================== 向量数据库 ==================
def store_to_vector_db(chunks, collection_name):
    """存储文本块到Chroma数据库"""
    client = chromadb.Client()

    # 使用中文embedding模型
    embed_func = embedding_functions.SentenceTransformerEmbeddingFunction(
        model_name="paraphrase-multilingual-MiniLM-L12-v2"
    )

    collection = client.get_or_create_collection(
        name=collection_name,
        embedding_function=embed_func
    )

    if collection.count() == 0:
        documents = [c for c in chunks if c]
        ids = [str(uuid.uuid4()) for _ in documents]
        collection.add(ids=ids, documents=documents)

    return collection


# ================== 知识问答引擎 ==================
def query_knowledge(question, collection, top_k=3):
    """查询相关知识点"""
    results = collection.query(
        query_texts=[question],
        n_results=top_k
    )
    return results['documents'][0]


def generate_response(question, context):
    """调用qwen-max生成回答"""
    system_prompt = """你是一个知识图谱助手，需要完成以下任务：
1. 准确回答用户提出的知识点问题，内容要较为详细
2. 关联展示10-15个相关知识点,并给出关联知识点所在章节位置，如2.7.3
3. 使用Markdown格式组织内容，包含章节链接（如存在）
4. 输出的结果内容，请减少符号的出现，尽量以纯文本文字的形式生成
示例格式：
  核心知识点： 
  知识点内容：

  关联知识点 
  相关知识点1: [简要说明]
  相关知识点2: [简要说明]"""

    user_prompt = f"问题：{question}\n相关上下文：{' '.join(context)}\n请按规范格式回答："

    response = Generation.call(
        model="qwen-max",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        result_format='message'
    )
    return response.output.choices[0].message.content


# ================== 主流程 ==================
if __name__ == "__main__":
    # 1. 数据预处理
    file_path = r"C:\Users\zhiqi\Desktop\王霞Python程序设计.txt"
    cleaned_text = load_and_clean_text(file_path)
    chunks = split_chinese_text(cleaned_text)

    # 2. 初始化向量数据库
    collection = store_to_vector_db(chunks, "python_knowledge")

    # 3. 交互问答
    while True:
        question = input("\n请输入知识点问题（输入q退出）: ")
        if question.lower() == 'q':
            break

        # 查询相关上下文
        context = query_knowledge(question, collection)
        print("\n正在生成回答...")

        # 生成结构化回答
        response = generate_response(question, context)
        print("\n" + "=" * 50)
        print(response)
        print("=" * 50 + "\n")
