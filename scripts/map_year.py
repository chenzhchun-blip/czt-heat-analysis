"""Draw four annual 1 km grid maps from the analysis output (Windows, Pillow)."""
import argparse
from bisect import bisect_left
import csv
import json
from pathlib import Path
from statistics import quantiles
from PIL import Image, ImageDraw, ImageFont


def records(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        yield from csv.DictReader(stream)


def draw(year, source, results, out):
    grid = {}
    for r in records(source):
        key = r["grid_id"].strip()
        if not key or key in grid:
            raise ValueError("输入表 grid_id 空白或重复")
        grid[key] = int(r["col"]), int(r["row"])
    if len(set(grid.values())) != len(grid):
        raise ValueError("格网行列重复")
    rows = list(records(results / "valid_grids.csv"))
    cuts = json.loads((results / "run_log.json").read_text(encoding="utf-8"))
    if cuts["year"] != year or len(rows) != cuts["valid"] or len(rows)<2:
        raise ValueError("年份或有效格网数不符")
    if len({r["grid_id"] for r in rows}) != len(rows):
        raise ValueError("年度表格网编号重复")
    xy = [grid[r["grid_id"]] for r in rows]
    temperatures = [float(r[f"LST{year}"]) for r in rows]
    threshold = quantiles(temperatures, n=10, method="inclusive")[-1]
    pop = [int(r["POP_GRP"])-1 for r in rows]
    forest = [int(r["FO_GRP"])-1 for r in rows]
    combination = [p==2 and f==0 for p,f in zip(pop,forest)]
    hot = [t>=threshold for t in temperatures]
    overlap = [2*int(h)+int(c) for h,c in zip(hot,combination)]
    n, nh, nc, both = len(rows), sum(hot), sum(combination), overlap.count(3)
    temp_breaks = [33.08,35.58,38.04,41.51]
    def labels(key):
        a,b=cuts["cuts"][key]
        return [f"低   ≤ {a:g}",f"中   > {a:g} 至 {b:g}",f"高   > {b:g}"]
    maps = [
        ("地表温度","选定观测日地表温度（°C）",[bisect_left(temp_breaks,t) for t in temperatures],
         ["#fff3ae","#fed477","#fd9c43","#ec5b2c","#ac242b"],["≤ 33.08","> 33.08 至 35.58","> 35.58 至 38.04","> 38.04 至 41.51","> 41.51"]),
        ("人口密度分组","人口密度（人/km²）",pop,["#e5e9f3","#9fafd1","#44538e"],labels("POP")),
        ("林地占比分组","格网内林地占比（%）",forest,["#e4ebd2","#94ba83","#30684c"],labels("FO")),
        ("高温区叠加","高温与高人口、低林地组合",overlap,["#deded7","#71a9ae","#f3ad65","#9c332f"],
         ["其余有效格网","仅属人口高组、林地低组","仅属高温区","高温且人口高、林地低"])]
    xs,ys=zip(*grid.values())
    xmin,ymin=min(xs),min(ys)
    scale=4
    width=(max(xs)-xmin+1)*scale
    height=(max(ys)-ymin+1)*scale
    out.mkdir(parents=True,exist_ok=True)
    for title,legend,values,colors,names in maps:
        image=Image.new("RGB",(width+610,height+230),"white")
        d=ImageDraw.Draw(image)
        def text(x,y,msg,size=27):
            d.text((x,y),msg,font=ImageFont.truetype("msyh.ttc",size),fill="#25333b")
        text(48,35,f"{year} 年长株潭都市圈{title}图",47)
        for (col,row),value in zip(xy,values):
            x=48+(col-xmin)*scale
            y=146+(row-ymin)*scale
            d.rectangle((x,y,x+scale-1,y+scale-1),fill=colors[value])
        x=width+100
        text(x,160,"↑ N",38)
        text(x,285,legend,30)
        for i,name in enumerate(names):
            y=365+i*65
            d.rectangle((x,y+4,x+34,y+35),fill=colors[i])
            text(x+50,y,name)
        if title=="高温区叠加":
            text(x,700,f"当年 P90 ≈ {threshold:.2f} °C")
            text(x,750,"高温区取达到分界的格网")
            text(x,855,"人口高组且林地低组的比例")
            text(x,915,f"高温区内   {both/nh:.1%}（{both:,}/{nh:,}）",25)
            text(x,970,f"全区内      {nc/n:.1%}（{nc:,}/{n:,}）",25)
        else:
            text(x,780,"分级沿用 2024 年分界")
        d.rectangle((x,height-60,x+100,height-50),fill="#303e46")
        d.rectangle((x+100,height-60,x+200,height-50),fill="#a5afb4")
        text(x,height-108,"0                   50 km",23)
        text(x,height-27,"投影距离 · 名义 1 km 格网",23)
        text(48,height+166,f"数据来源：长株潭格网属性表   |   有效格网 {n:,} 个   |   按格网计数",25)
        image.save(out/f"{year}_{title}.png",dpi=(300,300))
    print(year, f"P90={threshold:.6f}",f"overlap={both}/{nh}",f"baseline={nc}/{n}")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--year",required=True,type=int)
    for arg in ("input","results","output"):
        parser.add_argument("--"+arg,required=True,type=Path)
    args=parser.parse_args()
    draw(args.year,args.input,args.results,args.output)
