# 长株潭热环境课堂练习
Windows 电脑安装 Python 3.10 或以上版本，并确认可使用微软雅黑字体。点击 Code → Download ZIP，解压后打开能看到 scripts 的文件夹。在此处打开 PowerShell，安装出图依赖：

    python -m pip install Pillow

从课程共享资料获取「格网属性.csv」，放在 README.md 旁边。以 2018 年为例，复制以下三行。要换年份，只改第一行。重复运行时，请给 results 换一个新的目录名。

    $year = 2018
    python scripts/run_analysis.py --year $year --input 格网属性.csv --output "results/$year"
    python scripts/map_year.py --year $year --input 格网属性.csv --results "results/$year" --output "maps/$year"

打开 maps 中对应年份的高温区叠加图，对比高温区与全区两个比例。统计结果在 results 中。2015–2021 年显示“非基准年”属正常。智能体可按 SKILL.md 调用这两个脚本。本仓库目录结构以本页命令为准。
