import pandas as pd
import re
import os
from collections import Counter


def get_multiline_input(prompt):
    """获取多行文本输入"""
    print(prompt + "（输入空行结束）")
    lines = []
    while True:
        try:
            line = input()
            if line.strip() == '':
                break
            lines.append(line)
        except EOFError:
            break
    return '\n'.join(lines)


def validate_excel_path(prompt):
    """带校验的文件路径输入"""
    while True:
        path = input(prompt).strip()
        if not path:
            print("⚠️ 路径不能为空")
            continue
        if not os.path.exists(path):
            print(f"❌ 路径不存在: {path}")
            continue
        if not path.lower().endswith('.xlsx'):
            print("⚠️ 仅支持.xlsx格式文件")
            continue
        return os.path.normpath(path)


def calculate_coverage(original_text, table_path):
    """计算知识点覆盖率"""
    try:
        df = pd.read_excel(table_path, engine='openpyxl')

        # 智能列名检测（支持中英文混合）
        col_names = {'知识点', '知识要点', '关键点', 'key point', 'knowledge point'}
        knowledge_col = next((col for col in df.columns if any(n in str(col).lower() for n in col_names)), None)

        if not knowledge_col:
            return {"error": "未找到知识点列，请检查列名是否包含'知识点'等关键词"}

        # 增强型预处理
        def enhanced_preprocess(text):
            # 保留核心语义符号
            text = re.sub(r'[^\u4e00-\u9fa5a-zA-Z0-9\-_()（）\s&、]', ' ', str(text))
            # 统一分隔符为单个空格
            return re.sub(r'[\-\s_、&]+', ' ', text).lower().strip()

        # 处理知识点
        table_knowledge = set(df[knowledge_col].dropna().apply(enhanced_preprocess).tolist())
        table_knowledge.discard('')

        # 处理原始文本
        processed_text = enhanced_preprocess(original_text)

        # 语义增强匹配逻辑
        matched = []
        for kw in table_knowledge:
            # 情景1：直接包含匹配
            if kw in processed_text:
                matched.append(kw)
                continue

            # 情景2：拆分匹配（支持"构建流程-准备阶段"匹配"构建流程 准备阶段"）
            kw_parts = kw.split()
            if all(part in processed_text for part in kw_parts):
                matched.append(kw)
                continue

            # 情景3：部分匹配（至少有一个关键词段匹配）
            if any(part in processed_text for part in kw_parts):
                matched.append(kw)

        # 去重并计算
        matched = list(set(matched))
        coverage = len(matched) / len(table_knowledge) if table_knowledge else 0

        return {
            "total_keywords": len(table_knowledge),
            "matched_keywords": len(matched),
            "coverage_rate": f"{coverage:.2%}",
            "missing_keywords": sorted(table_knowledge - set(matched))
        }
    except Exception as e:
        return {"error": f"处理错误: {str(e)}"}


if __name__ == "__main__":
    try:
        # 获取原始文本
        original_text = get_multiline_input("请输入原始知识文本")
        if not original_text.strip():
            print("⚠️ 输入内容不能为空")
            exit()

        # 获取有效文件路径
        print("\n" + "=" * 40)
        table_path = validate_excel_path("请输入.xlsx文件路径（输入q退出）: ")

        # 执行计算
        print("\n🔄 正在分析覆盖率...")
        result = calculate_coverage(original_text, table_path)

        # 输出结果
        if "error" in result:
            print(f"\n❌ {result['error']}")
        else:
            print("\n" + "=" * 40)
            print(" 覆盖率分析结果")
            print(f"• 知识点总数: {result['total_keywords']}")
            print(f"• 匹配知识点: {result['matched_keywords']}")
            print(f"• 覆盖率: {result['coverage_rate']}")

            if result["missing_keywords"]:
                print("\n 未覆盖知识点:")
                print("\n".join(f"- {kw}" for kw in result["missing_keywords"]))

    except KeyboardInterrupt:
        print("\n操作已取消")