---
name: czt-heat-spearman
description: 在长株潭热环境六因素 q 分析后，对同年度共同有效格网的连续指标和 LST 计算 Spearman 秩相关。
---

# 年度相关方向复核

请在仓库根目录执行，使用 Python 3.10 或以上版本的标准库。先阅读根目录 SKILL.md，核实选日、单位和分组版本。若已有当年结果，复用对应目录。首次运行可依次执行以下 PowerShell 命令。

    $year = 2023
    python scripts/run_analysis.py --year $year --input 格网属性.csv --output "results/$year"
    python scripts/spearman.py --year $year --input 格网属性.csv --results "results/$year" --output "rho/$year.csv"

按年度分别更换第一行。已有输出请另取新文件名。核对 run_log.json 的年份、剔除数与有效数，按 grid_id 匹配 valid_grids.csv 与同一份原始宽表。遇到年度、样本、温度或组号不一致时停止，核对两次运行的输入版本。

读取 rho 目录下当年 CSV 的 year、factor、n、rho、reason。六个因素分别是人口密度、不透水面、耕地、林地、草地和水域占比。使用连续原值升序取秩，并列取平均秩，真实零值保留。样本不足或任一变量恒定时，报告空值和原因。用 Excel 对同一批数据的两列分别执行 RANK.AVG，再用 CORREL 复核两列秩。

将结果按因素代码与 q_results.csv 对照。报告各因素样本数、ρ、q、异常和输出位置。ρ 的符号描述单调关联方向，q 衡量分层解释力。空间关联不等于因果效应。基准年的 PASS 只适用于原分析脚本的验收项目。
