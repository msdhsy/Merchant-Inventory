import pandas as pd


def main(total_penalty, balance, merchant_id, product_name):
    """
    主函数：检查商家余额是否满足项目最低金额要求
    :param total_penalty: 总处罚金 (数值)
    :param balance: 余额 (数值)
    :param merchant_id: 商家ID (字符串或数字均可)
    :param product_name: 产品名称/类型 (字符串，用于未参与高级项目时的兜底判断)
    :return: bool 类型结果
    """

    # 1. 定义项目名称与最低金额的映射关系
    project_thresholds = {
        '金牌项目': 15000,
        '雏鹰项目': 10000,
        '新星项目': 8000,
        '普通项目': 5000,
        'KA项目': 20000,
        '电脑同城': 30000
    }

    # 定义特殊项目一的关键词列表
    special_project_1_keywords = [
        "随身充电宝", "手机支架", "手机充电器", "车载充电器", "自拍杆",
        "手机投屏器", "充电电池", "手机", "手机电竞手柄/遥杆", "手机散热器",
        "车载支架", "手机配件", "充电宝", "主机", "办公台式机", "显卡",
        "游戏台式机", "平板配件", "电子阅读器(含星水平板)", "显示器校色仪",
        "笔记本游戏本一体机", "电脑配件", "组装机", "平板", "电脑清洗工具"
    ]

    # 默认的基础项目金额
    base_special_1 = 3000  # 特殊项目一：手机/电脑类
    base_special_2 = 2000  # 特殊项目二：其他

    # 2. 读取Excel文件
    file_path = '/Users/mac/Desktop/5月/夏哥需求/项目参与汇总数据_20260517162323_790315.xlsx'
    try:
        df = pd.read_excel(file_path)
    except Exception as e:
        print(f"读取Excel失败: {e}")
        return False

    # 3. 查找对应的商家ID
    df['商家ID'] = df['商家ID'].astype(str)
    matched_rows = df[df['商家ID'] == str(merchant_id)]

    if matched_rows.empty:
        print(f"未找到商家ID: {merchant_id}")
        return False

    row = matched_rows.iloc[0]

    # 4. 判断参加了哪些项目，并获取对应的最低金额列表
    joined_projects = []
    for col_name, threshold in project_thresholds.items():
        val = row.get(col_name)
        # 只要单元格不为空且不为特定的否定词，就视为参与了该项目
        if pd.notna(val) and str(val).strip() not in ['', '-', '否', '无']:
            joined_projects.append(threshold)

    # 5. 确定最终需要的门槛金额
    if joined_projects:
        # 如果参与了好几个项目则取最大金额来算
        required_amount = max(joined_projects)
    else:
        # 都是未参与的情况：进行字符串关键词匹配
        product_name_str = str(product_name)
        # 使用 any() 判断 product_name 中是否包含列表中的任意一个关键词
        is_matched = any(keyword in product_name_str for keyword in special_project_1_keywords)

        if is_matched:
            required_amount = base_special_1  # 命中特殊项目一
            print(f"未参与高级项目，命中特殊项目一关键词，门槛为: {required_amount}")
        else:
            required_amount = base_special_2  # 未命中，按特殊项目二计算
            print(f"未参与高级项目，未命中特殊关键词，按特殊项目二计算，门槛为: {required_amount}")

    # 6. 计算 余额 - 总处罚金 是否大于等于对应项目的金额
    available_balance = float(balance) - float(total_penalty)
    result = available_balance >= required_amount

    print(f"商家 {merchant_id} 可用余额: {available_balance}, 所需最低金额: {required_amount}, 校验结果: {result}")

    return result