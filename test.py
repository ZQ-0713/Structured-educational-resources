import pandas as pd
import numpy as np
import seaborn as sns
import matplotlib.pyplot as plt
from scipy import stats



# ===== 新增字体配置 =====
plt.rcParams['font.family'] = 'Times New Roman'  # 全局字体设置
plt.rcParams['mathtext.default'] = 'regular'     # 数学符号字体修正

# ========== 数据加载 ==========
def load_data(file_path):
    try:
        # 检查文件扩展名并选择合适的读取方法
        if file_path.endswith('.csv'):
            data = pd.read_csv(file_path)
        elif file_path.endswith('.xlsx') or file_path.endswith('.xls'):
            data = pd.read_excel(file_path)
        else:
            raise ValueError("Unsupported file format. Please provide a .csv or .xlsx file.")
        return data
    except FileNotFoundError:
        print(f"Error: The file '{file_path}' does not exist. Please check the file path.")
    except Exception as e:
        print(f"An error occurred while loading the file: {e}")

# 示例调用
file_path = r"C:\Users\zhiqi\Desktop\实验.xlsx"  # 使用原始字符串避免转义问题
data = load_data(file_path)
# ========== 数据预处理 ==========
df_long = pd.melt(data,
                  value_vars=['qwen-max', 'gpt-3.5', 'Expert', 'F(T)'],
                  var_name='group',
                  value_name='score')

# ========== 可视化参数 ==========
palette = {
    'qwen-max': '#2E86C1',  # 通义千问蓝
    'gpt-3.5': '#A5D08D',  # GPT浅绿
    'Expert': '#E74C3C',  # 专家红
    'F(T)': '#9B59B6'  # 最终紫
}

# ========== 绘图核心 ==========
plt.figure(figsize=(10, 6), dpi=300)
sns.set_theme(style="whitegrid")


# ---- 1. 箱线图（颜色统一） ----
box = sns.boxplot(
    x='group', y='score', data=df_long,
    palette=palette, width=0.6,
    linewidth=1.5, flierprops={
        'markerfacecolor': 'auto',  # 异常点颜色与箱体一致
        'markeredgecolor': 'auto'  # 移除黑色边框
    },
    order=['qwen-max', 'gpt-3.5', 'Expert', 'F(T)']
)

# ---- 2. 密度曲线（精确对齐） ----
n_groups = len(df_long['group'].unique())
x_offset = np.linspace(-0.4, 0.4, n_groups)  # 水平偏移量

for i, group in enumerate(['qwen-max', 'gpt-3.5', 'Expert', 'F(T)']):
    group_data = df_long[df_long['group'] == group]['score']

    # 使用KDE精确估计
    kde = stats.gaussian_kde(group_data)
    x = np.linspace(group_data.min(), group_data.max(), 100)
    y = kde(x)

    # 标准化并偏移到箱体位置
    y_norm = (y - y.min()) / (y.max() - y.min()) * 0.4  # 控制高度
    plt.fill_betweenx(
        x, i - y_norm, i + y_norm,
        color=palette[group], alpha=0.2
    )

# ---- 3. 统计标注 ----
plt.text(0.5, 105, "", ha='center', fontsize=10)
plt.text(3, data['F(T)'].median(), f"",
         ha='center', va='center', color=palette['F(T)'], fontsize=12)

# ========== 样式优化 ==========
plt.ylim(70, 96)
plt.xlabel('')
plt.ylabel('Quality Score (0-100)', fontsize=12, fontname='Times New Roman')
plt.title('Human-LLM Collaborative Evaluation', fontsize=14, pad=20, fontname='Times New Roman')

# 调整X轴标签位置
plt.xticks(
    [0, 1, 2, 3],
    ['Qwen-Max\n', 'GPT-3.5\n', 'Expert\n', 'Final Score\n'],
    fontsize=10,
    fontfamily='Times New Roman'
)
# 统计标注字体同步
plt.text(0.5, 105, "", ha='center', fontsize=10, fontname='Times New Roman')
plt.text(3, data['F(T)'].median(), f"",
         ha='center', va='center', fontsize=12, fontname='Times New Roman')

plt.tight_layout()
plt.savefig('final_plot.png', bbox_inches='tight')
plt.show()