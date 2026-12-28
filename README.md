# WrenchPatch · 一次六维读数能区分左右标区吗？

给定一次静态力与力矩读数，WrenchPatch 计算平板上所有与读数相容的接触点。在**接触点必在左右两个闭标区的并集内**这一先验下，程序从给定候选中选出仍能只命中目标区的最大力矩误差半宽，并给出首次冲突时的两个见证点。

[主例](examples/left.json) 的答案是 **4 N·mm**。下一档 6 N·mm 时，右区多出一条线段。它的面积为零，却已经足以让左右两种解释都成立。

![主例两档对照。灰色虚线是整板可行集的轮廓，6 N·mm 时右区边界上出现橙色线段。](docs/transition.svg)

## 快速上手

使用 Python 3.11 或更高版本，在仓库根目录运行。只用标准库，无需安装依赖或启动服务。

```bash
export CUDA_VISIBLE_DEVICES="" OMP_NUM_THREADS=2 PYTHONDONTWRITEBYTECODE=1
python3 -m wrenchpatch scan examples/left.json
python3 -m wrenchpatch demo --out wrench-demo.html
```

双击本地的 [wrench-demo.html](wrench-demo.html) 即可离线演示。文件内嵌八个合成样例、完整计算结果和交互代码，可以单独复制到其他电脑。

1. 默认显示主例的 4 N·mm 档。灰色轮廓表示整板可行集，左区只占其中一部分。
2. 切换“仅看整板”撤下标区先验，观察间隙中的可行点 `(5,4)`。展开“查看精确顶点”可核对坐标。
3. 恢复标区先验，点击“查看首次冲突”跳到 6 N·mm。沿右区左边界找到线段，核对左右见证点各自的三轴预测值、绝对误差与半宽。点选图中标记或回算卡片可以高亮对应见证点。

## 手算主例

平板位于 `z=0`，接触点为 `r=(x,y,0)`。假设只有一个点力，力向量精确已知，且无自由力偶。力矩均关于板坐标原点给出。令 τ 为力矩读数，τ̂ 为预测力矩，三轴分别满足同一半宽 h 的闭区间约束。

```text
τ̂ = r × F = (y Fz, −x Fz, x Fy − y Fx)
|τ̂ᵢ − τᵢ| ≤ h       i ∈ {x, y, z}
```

主例取 `F=(2,2,2) N`、`τ=(8,−6,−2) N·mm`，故 `τ̂=(2y,−2x,2x−2y)`。板面为 `[0,10] × [0,8]`，左区到 `x=4`，右区从 `x=6` 开始。以下长度均用 mm。

### h = 4 N·mm，只有左区相容

逐轴代入得 `2 ≤ y ≤ 6`、`1 ≤ x ≤ 5`、`−3 ≤ x−y ≤ 1`。整板可行集的顶点依次为

```text
(1,2)  (3,2)  (5,4)  (5,6)  (3,6)  (1,4)
```

在边长 4 的正方形上切去两个直角边各长 2 的三角形，剩余面积为 `16 − 2 × 2 = 12 mm²`。其中 `4 < x ≤ 5` 的部分是宽 1、两条平行边长 3 和 2 的梯形。左区面积为 `12 − (3+2)/2 = 19/2 mm²`。可行点的 x 最大为 5，达不到右区。点 `(5,4)` 仍与读数相容，只有引入标区先验才能排除它。

### h = 6 N·mm，右区出现一条线

三个约束放宽到 `1 ≤ y ≤ 7`、`0 ≤ x ≤ 6`、`−4 ≤ x−y ≤ 2`。右区要求 `x ≥ 6`，故只能取 `x=6`。代入第三个约束得到 `4 ≤ y ≤ 10`，再与第一个约束相交，留下 **`x=6, 4 ≤ y ≤ 7`**。

| 见证点 (mm) | 预测 τ̂ (N·mm) | 逐轴绝对误差 (N·mm) |
|---|---|---|
| 左区 (0,1) | (2,0,−2) | (6,6,0) |
| 右区 (6,4) | (8,−12,4) | (0,6,6) |

两点的每一轴误差都不超过 6。落在误差边界上也算相容，故右区从空集变成线段时就已发生冲突。

## 输入与接口

`scan FILE` 接收一个 UTF-8 JSON 对象。下列六个字段必须全部出现，不接受额外字段或重复键。

```json
{
  "plate_mm": [0, 10, 0, 8],
  "split_mm": [4, 6],
  "target": "left",
  "force_n": [2, 2, 2],
  "torque_nmm": [8, -6, -2],
  "half_widths_nmm": [0, 2, 4, 6, 8]
}
```

- `plate_mm` 为 `[xmin, xmax, ymin, ymax]`，`split_mm` 为 `[left_max, right_min]`。要求 `xmin < left_max ≤ right_min < xmax` 且 `ymin < ymax`。两区与板等高，横向范围分别为 `[xmin, left_max]` 和 `[right_min, xmax]`。共边上的点同时属于两区，两个见证点可以重合。
- `target` 只能取 `"left"` 或 `"right"`。`force_n` 和 `torque_nmm` 均为按 x、y、z 排列的三元素数组，单位分别为 N 和 N·mm。
- `half_widths_nmm` 为含 1 至 5 个非负整数的严格递增数组。所有数值字段只接受 JSON 整数，拒绝布尔值、浮点数、非有限数和数字字符串。

也可以在 Python 中直接调用同一个 `scan(data) -> dict`。输入不合法时抛出 `ValueError`。

```python
import json
from pathlib import Path
from wrenchpatch import scan

data = json.loads(Path("examples/left.json").read_text(encoding="utf-8"))
result = scan(data)
print(result["max_ok_nmm"], result["first_conflict_nmm"])  # 4 6
print(result["witnesses_mm"])  # {'left': ['0', '1'], 'right': ['6', '4']}
```

### 输出

`scan` 命令成功时只向标准输出写一个 JSON 对象。合法输入即使无可用档也返回退出码 0。文件或格式错误返回 2，标准输出为空，标准错误指明文件或字段。

| 字段 | 含义 |
|---|---|
| `target` | 输入指定的目标区 |
| `max_ok_nmm` | 目标区非空且另一区为空的最大候选半宽，无可用档为 `null` |
| `first_conflict_nmm` | 两区同时非空的首个候选半宽，未冲突为 `null` |
| `witnesses_mm` | 首次冲突时 `left`、`right` 各取一个先按 x 再按 y 最小的顶点，未冲突为 `null` |
| `levels` | 按输入顺序逐档列出 `h_nmm`、`state` 和独立计算的 `board`、`left`、`right` |

`state` 可取 `left_only`、`right_only`、`both`。若两区均空，整板仍有解时为 `gap_only`，整板也无解时为 `empty`。两者均不可选。**0 是合法档位**，判断结果是否存在应检查 `null`，Python 中对应 `None`。

每个几何对象包含 `kind`、`vertices_mm` 和 `area_mm2`。顶点坐标与面积用最简有理数字符串表示，例如 `"1/3"`、`"19/2"`。空集 `empty` 的顶点数组为空，孤点 `point` 只有一个顶点，线段 `segment` 两端点按字典序排列。三者面积均为 `"0"`，请用 `kind` 判空。多边形 `polygon` 从字典序最小顶点逆时针排列，省去重复首点与边上的冗余点。

## 八个可复查的样例

两个档位列的单位均为 N·mm。

| 文件 | 最大可用 | 首次冲突 | 观察重点 |
|---|---:|---:|---|
| [left.json](examples/left.json) | 4 | 6 | 右区从空集变成线段 |
| [right.json](examples/right.json) | 4 | 6 | 目标改为右区，前三档仅右区相容 |
| [gap.json](examples/gap.json) | `null` | 2 | 首档只有间隙点 (5,4)，下一档两区均有解 |
| [flat.json](examples/flat.json) | `null` | 0 | 力平行板面，线段从 (0,3) 延伸至 (10,3) |
| [impossible.json](examples/impossible.json) | `null` | `null` | x 轴预测力矩恒为 0，与读数 1 不相容 |
| [fraction.json](examples/fraction.json) | 0 | `null` | 左区孤点 (1/3,2) 精确保留 |
| [late.json](examples/late.json) | 2 | `null` | 首档空，下一档出现 (0,4) 到 (0,5) 的线段 |
| [zero.json](examples/zero.json) | `null` | 0 | 整板 80 mm² 均相容，零读数无法证明发生了接触 |

## 计算与验证

每一轴写成 `a x + b y`，对应两个闭半平面 `a x + b y ≤ τᵢ + h` 和 `−a x − b y ≤ h − τᵢ`。分别加入整板、左区或右区的四条矩形约束。恒零行若与限值矛盾则直接判空，否则略过。算法无需除以 Fz，因此也能处理平行于板面的力。

矩形保证交集有界。枚举非平行边界线的交点，保留满足全部约束者，可以捕获所有顶点，包括线段端点和孤点。精确去重后用单调链求凸包，以鞋带公式计算面积。几何计算和力矩回算使用 `fractions.Fraction`，只有 SVG 绘图时才转换为浮点数。

增大半宽只会扩大或保持各区域的可行集。目标区可能在较粗档才出现，因此程序枚举所有候选。首次冲突之后的候选必然也冲突。

```bash
python3 -m unittest discover -s tests -v
```

测试覆盖几何、选档、命令行和离线 HTML。对八个样例逐顶点独立回算三维叉积，检查矩形边界、面积和相邻档位的集合嵌套，并核对页面内嵌结果与命令行输出。

## 适用范围

本工具只分析一次合成静态读数。整板空集仅说明读数与所给模型、板面范围及误差约束不相容。多点接触、自由力偶、力本身不确定、坐标系未对齐均超出模型范围。结果不能用于判定设备故障或还原真实接触位置。

只有在均匀量化、就近舍入、无饱和且无其他误差的假设下，才能把半宽的两倍解释为量化步长。选档只比较输入列出的候选，不外推连续阈值，也不给出真实传感器选型结论。

WrenchPatch v0.1.0 · Wangyu Sun (HIAS, UCAS) · [GitHub](https://github.com/yuezhihuafou/wrench-patch) · [MIT 许可](LICENSE)
