from openai import OpenAI
import pandas as pd
import re

# API配置
api_key =
base_url =


def get_multiline_input(prompt):
    """获取多行文本输入"""
    print(prompt)
    lines = []
    while True:
        try:
            line = input()
            if line.strip() == '':  # 空行表示结束输入
                break
            lines.append(line)
        except EOFError:
            break
    return '\n'.join(lines)


def get_answer(messages):
    """获取API响应"""
    client = OpenAI(api_key=api_key, base_url=base_url)
    response = client.chat.completions.create(
        model="qwen-max",
        messages=messages,
        temperature=1,
        top_p=1
    )
    return response.choices[0].message.content


def sanitize_filename(filename, max_length=50):
    """清理文件名"""
    clean_name = re.sub(r'[^\w.-]', '_', filename)
    return clean_name[:max_length].strip('_')


def parse_markdown_table(response):
    """解析Markdown表格"""
    lines = [line.strip() for line in response.split('\n') if line.strip()]

    # 寻找表头
    headers = []
    data = []
    for line in lines:
        if line.startswith('|'):
            cells = [cell.strip() for cell in line.split('|')[1:-1]]
            if not headers:
                headers = cells
            else:
                if '---' not in line and len(cells) == len(headers):
                    data.append(cells)

    return pd.DataFrame(data, columns=headers) if headers and data else None


def extract_knowledge_points(text):
    """提取知识点"""
    messages = [
        {'role': 'system',
         'content': '''你是一个资深知识管理专家，擅长从复杂文本中提取结构化知识。请遵循以下原则：
          1、 深度理解文本中的技术概念和逻辑关系
          2️、 精确识别核心知识点并规范命名
          3️、 确保知识点与原始文本语义一致性'''},
        {'role': 'user', 'content': f'''请从以下文本提取结构化知识：
            - 使用Markdown表格格式
            - 包含三列：序号、知识点名称、详细说明
            - 内容简明扼要
            文本内容：
            {text}'''}
    ]
    try:
        response = get_answer(messages)
        df = parse_markdown_table(response)
        return df.to_dict(orient='records') if df is not None else None
    except Exception as e:
        print(f"知识提取失败: {e}")
        return None


def save_to_excel(data, filename):
    """保存到Excel"""
    if not data:
        return False

    try:
        df = pd.DataFrame(data)
        if not filename.lower().endswith('.xlsx'):
            filename += '.xlsx'
        df.to_excel(filename, index=False, engine='openpyxl')
        print(f"\n✅ 文件保存成功: {filename}")
        return True
    except Exception as e:
        print(f"\n❌ 保存失败: {e}")
        return False


if __name__ == "__main__":
    try:
        # 获取输入内容
        content = get_multiline_input("请输入教育资源文本：")
        if not content.strip():
            raise ValueError("输入内容不能为空")

        # 处理内容
        print("\n🔄 正在分析内容，请稍候...")
        table_data = extract_knowledge_points(content)

        if not table_data:
            print("\n⚠️ 未提取到有效知识点")
            exit()

        # 获取文件名
        default_name = "知识点表格"
        print(f"\n当前内容共提取到 {len(table_data)} 条知识点")
        user_input = input(f"请输入保存文件名（默认: {default_name}）：").strip()

        # 处理文件名
        filename = sanitize_filename(user_input) if user_input else default_name

        # 保存文件
        if save_to_excel(table_data, filename):
            print("\n 操作完成！")
        else:
            print("\n⚠️ 文件保存失败")

    except KeyboardInterrupt:
        print("\n操作被用户中断")
    except Exception as e:
        print(f"\n❌ 发生错误: {str(e)}")
