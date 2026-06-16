import pandas as pd

# 1. 读取你的Excel
df = pd.read_excel(r'/Users/mac/Desktop/5月/测试.xlsx')

# 2. 获取影刀传过来的商家ID
target_id = 租赁商_id.get_text()

# 3. 【关键修改】提前初始化 status 变量，防止后面找不到变量报错
status = ""

# 4. 找到这一行
row = df[df['商家ID'] == target_id]

# 5. 判断是否找到了商家，并检查“电脑同城”列
if not row.empty:
    # 直接取“电脑同城”这一格的值（iloc[0] 表示取找到的第一行）
    cell_value = row['电脑同城'].iloc[0]

    # 判断这一格是不是空的（排除 None, NaN, 或者纯空格的情况）
    if pd.notna(cell_value) and str(cell_value).strip() != "":
        status = "电脑同城"
    else:
        status = "非电脑同城"  # 找到了商家，但该列是空的
else:
    status = "未找到该商家ID"  # 没找到商家

# 6. 把最终结果传给影刀后续的步骤使用
output_status = status

