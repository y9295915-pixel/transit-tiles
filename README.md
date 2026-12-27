# Transit Tiles

Compare scheduled public transport with estimated driving time on a north-up grid of origins. Generate an SVG heatmap and a CSV table locally. Inspired by [open-source-ideas #417](https://github.com/open-source-ideas/ideas/issues/417).

## Offline quick start

Extract the ZIP and run these commands with Python 3.11+ from the extracted directory. No third-party packages are needed for offline analysis. Remove the directory to uninstall.

```sh
python tiles.py example.json report --km 5
python -B -m unittest -v
```

Open report/map.svg in a browser. Hover over a cell for names and southwest coordinates. Open report/cells.csv for numeric values. Use a **new** output directory each run. The synthetic West cell has two itineraries among three pairs. Ratios 1 and 2 give a median of 1.5. Hill has no itinerary. Pale cells were never sampled.

![Synthetic grid](sample/map.svg)

## Sample Swiss routes

Choose a date covered by the current timetable and replace the example date. Use public locations only. Running collect.py transmits coordinates to [Swiss Transport API](https://transport.opendata.ch/docs.html) and [OSRM](https://project-osrm.org/). It needs Europe/Zurich timezone data. If your Python lacks it, install tzdata with `python -m pip install tzdata`.

```sh
python collect.py points.csv 2027-01-12T08:00 trips.json --sample 1 --seed 1
python tiles.py trips.json swiss --km 5
```

Supply WGS84 points with role from or to. Each origin gets a seeded random sample of destinations without replacement. Omit --sample for all destinations. Use the same destination set and departure time for comparisons. The sampler is for occasional small checks, limited to 12 pairs, with two seconds between pairs. Respect service policies. Do not batch public requests. Failures stop collection. API availability, coverage and timetables can change.

## Reading results

- Each input file has one ISO departure with UTC offset and a routes array. Each route has origin and destination arrays [name, latitude, longitude], positive car_s and positive transit_s in seconds. Use null for transit_s only when no itinerary was returned. See example.json for the exact format. Larger local datasets can come from your own provider.
- Transit time runs from the requested departure to the earliest eligible arrival among up to four suggestions, including initial waiting and walking legs supplied by the provider. OSRM estimates static driving time, excluding live traffic, parking and walking from the parked car. Road snaps over 500 m stop collection.
- Each pair has equal weight. Color uses the median of individual transit_s / car_s ratios among found itineraries. Read found/pairs alongside it. No itinerary is not proof of no service. The grid uses a local equirectangular approximation anchored at the southernmost latitude and westernmost longitude of the origins. Grid indices start at zero. Limit 60 cells per axis. Use regional inputs away from the date line. Changing origins can shift the grid.
- Small or differently sampled sets do not support city rankings. The chart footer credits the default sampler. For custom data document its source separately. No real route responses are bundled.

## 中文说明

Transit Tiles 将出发地按地理位置分格，比较公共交通与驾车耗时。解压后在目录中运行第一组命令。用浏览器打开 report/map.svg，查看 report/cells.csv 中的分格统计。每次指定新的输出目录，不覆盖旧成果。示例全部为模拟数据。

在线采样仅针对瑞士。将第二组命令的日期改为时刻表覆盖的当地日期。按 points.csv 填写公共起终点，坐标会发往外部服务，请勿填私人地址。每个起点随机选择指定数量的目的地，省略 --sample 会使用全部目的地。单次上限 12 对，离线分析不受此数量限制。Windows 如缺少时区库，可运行 `python -m pip install tzdata`。

图中北向上，单元格显示每条可查路线的公交耗时除以驾车耗时后的中位数。公交包含初始等待和接口提供的步行段，驾车未计实时拥堵和停车。分数表示查到方案的数量与采样总数。没有方案的线路不进入中位数，浅灰色表示未采样。比较区域时应使用相同目的地和出发时刻。小样本不能用于城市排名。

## Credits

MIT for project code and original examples. No third-party libraries or responses are redistributed. Online routing uses transport.opendata.ch and OSRM with [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright). Provider terms apply to retrieved data.
