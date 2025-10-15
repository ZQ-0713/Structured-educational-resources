from openai import OpenAI
import pandas as pd
import re

# API配置
# 通义-Max
# api_key =
# base_url =


# # Gpt-3.5
api_key =
base_url =
def get_evaluation(table_path):
    """调用大模型进行表格评价"""
    try:
        # 读取生成的Excel表格
        df = pd.read_excel(table_path)
        table_content = df.to_markdown(index=False)

        # 构造大模型提示词
        messages = [
            {
                "role": "system",
                "content":
                    '''您作为非常严格的知识工程质量评估专家，请按照以下标准进行结构化评分：
    
                    # 评分标准
                    1. 知识质量 (50%权重)
                    - 完整性：覆盖文本核心要素（概念/流程/技术）
                    - 准确性：无事实错误或过度解读
                    - 扣分规则：遗漏关键知识点扣5-10分，核心错误扣20分
    
                    2. 分类的合理性 (30%权重)
                    - 逻辑维度：主分类（核心概念/构建流程等）是否恰当
                    - 层次维度：子分类是否形成逻辑树
                    - 扣分规则：主分类错误扣10分/处，子分类混乱扣5分/处
    
                    3. 表格的可读性和结构化程度 (20%权重)
                    - 视觉呈现：行列对齐、分层缩进等排版要素
                    - 信息层级：是否通过标题行、分隔符区分内容层次
                    - 扣分规则：排版混乱扣5分，层级缺失扣3分/处
    
                    # 输出要求
                    - 分数格式：0.0-100.0浮点数，精确到小数点后一位
                    - 结果格式：最终得分：[分数] | 扣分项：[数量]
                    - 理由说明：分项说明扣分原因，并提供改进建议
    
                    # 示例
                    输入文本："知识图谱构建包含数据采集、知识表示两个阶段..."
                    示例输出：
                    最终得分：76.5 | 扣分项：3个
                    - 知识质量(-15)：缺失'知识融合'阶段（-10），错误描述表示方法（-5）  
                    - 分类的合理性(-8)：主分类错误（构建流程→技术组成）（-5），子分类缺失阶段标记（-3）
                    - 表格可读性(-0.5)：缺少子类缩进（-0.5）'''
            },
            {
                "role": "user",
                "content": f"请评价以下知识表格：\n\n{table_content}"
            }
        ]

        # 调用API
        client = OpenAI(api_key=api_key, base_url=base_url)
        response = client.chat.completions.create(
            # model="qwen-max",
            model="gpt-3.5-turbo",
            messages=messages,
            temperature=0.3  # 降低随机性保证评分稳定性
        )

        return response.choices[0].message.content
    except Exception as e:
        print(f"表格读取失败: {str(e)}")
        return None


def parse_evaluation(response):
    """解析大模型返回的评价结果"""
    try:
        # 使用正则表达式提取分数和理由
        score_match = re.search(r"(\d{1,3}\.\d)", response)
        reason_match = re.search(r"评分理由[:：](.+?)(?=\n|$)", response, re.DOTALL)

        if score_match and reason_match:
            return {
                "score": float(score_match.group(1)),
                "reason": reason_match.group(1).strip()
            }
        return {"error": "评价结果解析失败"}
    except Exception as e:
        return {"error": str(e)}


# 使用示例
if __name__ == "__main__":
    table_path = input("请输入要评价的表格路径（.xlsx）: ")
    response = get_evaluation(table_path)

    if response:
        print("\n=== 大模型评价结果 ===")
        print(response)

        parsed = parse_evaluation(response)
        if "error" not in parsed:
            print(f"\n解析结果：\n分数：{parsed['score']}\n理由：{parsed['reason']}")
        else:
            print("解析失败:", parsed["error"])
