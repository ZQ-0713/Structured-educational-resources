import webbrowser

import dashscope
import json
import networkx as nx
from pyvis.network import Network
from IPython.display import HTML

# API配置
dashscope.api_key =
dashscope.base_url =


def get_input_text():
    """交互式获取多行文本输入"""
    print("请粘贴或输入知识文本（输入空行后回车结束）：")
    lines = []
    while True:
        try:
            line = input()
            if line.strip() == "":
                break
            lines.append(line)
        except EOFError:
            break
    return "\n".join(lines)


def knowledge_extraction(text):
    """基于大模型的知识三元组抽取"""
    system_prompt = """
    # 知识点实体与关系抽取专家指令

    ## 角色定位
    您是知识图谱构建专家，擅长从学术文本中提取结构化知识

    ## 处理流程
    1. 领域分析：
       - 学科判断：输出主学科+交叉学科（如"计算机科学/应用数学"）
       - 场景分类：概念定义/原理阐述/案例分析/方法对比

    2. 实体抽取：
       - 类型包括：
         • 核心概念（量子纠缠） 
         • 理论定律（欧姆定律）
         • 技术方法（随机森林）
         • 专属术语（边际效用）
         • 历史事件（工业革命）
       - 排除项：
         × 泛指类别（算法、经济现象）
         × 描述性语句
         × 属性/量词（持续时间、效率）

    3. 关系挖掘：
       - 关系类型：
         ▸ 层级：is-a（卷积神经网络→深度学习）
         ▸ 组成：part-of（CPU→计算机）
         ▸ 因果：leads-to（温度升高→体积膨胀）
         ▸ 属性：has-property（金属→导电性）
         ▸ 应用：used-in（傅里叶变换→信号处理）
         ▸ 对比：vs（SVM vs 逻辑回归）
       - 方向标记：
         → 单向作用
         ↔ 双向关系

    ## 输出规范
    严格生成如下JSON结构：
    {
      "domain": "主学科/交叉学科",
      "scenario": "场景类型",
      "entities": [
        {"id": 1, "name": "实体", "type": "实体类型"},
        ...
      ],
      "relations": [
        {"source": 1, "target": 2, "type": "关系类型", "direction": "方向符号"},
        ...
      ]
    }
    """

    user_prompt = f"待分析文本：{text}\n请按规范输出分析结果："

    try:
        response = dashscope.Generation.call(
            model='qwen-max',
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            result_format='message'
        )

        # 添加响应诊断（关键调试步骤）
        print("原始API响应:", response)  # 打印完整响应对象
        response_content = response.output.choices[0].message.content

        # 增加空响应校验
        if not response_content.strip():
            print("错误：API返回空内容")
            return default_output()

        # 新增代码块标记清理
        if response_content.startswith('```json'):
                response_content = response_content[7:-3].strip()  # 移除首尾标记
        elif response_content.startswith('```'):
                response_content = response_content[3:-3].strip()  # 通用处理

        # 添加转义字符处理（防御性编程）
        response_content = response_content.replace('\\n', '\n').replace('\\t', '\t')


        # 安全解析JSON
        try:
            result = json.loads(response_content)
        except json.JSONDecodeError as e:
            print(f"JSON解析失败: {str(e)}")
            print("无效JSON内容:", response_content)
            return default_output()

        return validate_output(result)

    except dashscope.exception.AuthenticationError as e:
        print(f"认证失败: {e.message}")
        return default_output()
    except dashscope.exception.APIReachLimitError as e:
        print(f"API限额已耗尽: {e.message}")
        return default_output()
    except Exception as e:
        print(f"未知错误: {str(e)}")
        return default_output()


def validate_output(data):
    """输出结构验证"""
    required_keys = {'domain', 'scenario', 'entities', 'relations'}
    if not required_keys.issubset(data.keys()):
        return default_output()

    # 实体ID唯一性校验
    ids = {e['id'] for e in data['entities']}
    if len(ids) != len(data['entities']):
        return default_output()

    # 关系端点存在性验证
    valid_relations = []
    for rel in data.get('relations', []):
        if rel['source'] in ids and rel['target'] in ids:
            valid_relations.append(rel)

    return {
        "domain": data.get('domain', '未知领域'),
        "scenario": data.get('scenario', '未分类'),
        "entities": data['entities'],
        "relations": valid_relations
    }


def default_output():
    """默认空输出"""
    return {
        "domain": "未知领域",
        "scenario": "未分类",
        "entities": [],
        "relations": []
    }


def build_knowledge_graph(data):
    """构建网络图结构"""
    G = nx.DiGraph()

    # 添加节点
    node_mapping = {}
    for entity in data['entities']:
        G.add_node(entity['id'],
                   label=entity['name'],
                   group=entity['type'],
                   title=entity['type'])
        node_mapping[entity['name']] = entity['id']

    # 添加边
    for rel in data['relations']:
        if rel['source'] in G.nodes and rel['target'] in G.nodes:
            G.add_edge(rel['source'], rel['target'],
                       label=rel['type'],
                       title=rel['type'])

    return G


def visualize_graph(G):
    """可视化"""
    net = Network(height="800px", width="100%",
                  directed=True, notebook=False)
    net.from_nx(G)

    # 动态调整布局参数
    net.set_options("""
    {
      "physics": {
        "stabilization": {
          "enabled": true,
          "iterations": 100
        },
        "barnesHut": {
          "gravitationalConstant": -5000,
          "springLength": 200
        }
      },
      "nodes": {
        "font": {
          "size": 25
        },
        "borderWidth": 2,
        "shadow": true
      },
      "edges": {
        "font": {
          "size": 20
        },
        "smooth": {
          "type": "continuous"
        }
      }
    }
    """)

    net.save_graph("knowledge_graph.html")
    webbrowser.open("knowledge_graph.html")


# 使用示例
def main():
    """主执行流程"""
    # 获取输入
    input_text = get_input_text()
    if len(input_text.strip()) < 10:
        print("输入文本过短，请提供至少10个字符的有效内容")
        return

    # 知识抽取
    print("\n正在分析文本...")
    kg_data = knowledge_extraction(input_text)

    # 打印结构化结果
    print("\n抽取结果：")
    print(json.dumps(kg_data, indent=2, ensure_ascii=False))

    # 构建图谱
    print("\n构建知识网络中...")
    graph = build_knowledge_graph(kg_data)

    # 可视化
    print("\n生成可视化图表...")
    visualize_graph(graph)
    print("可视化结果已保存至 knowledge_graph.html")


if __name__ == "__main__":
    main()
