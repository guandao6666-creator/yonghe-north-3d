# 固始县永和高级中学（北永和）3D 校园建模与交互式漫游网站

基于 **Blender 5.3.1**（程序化 Python 建模 + PBR 材质 + 航拍动画）与 **Three.js + Vite**（Draco 压缩 GLB）构建的固始县永和高级中学（北永和 / 校本部）三维数字校园项目。

- **在线漫游地址**：https://永和高中.love （备用：https://yonghe-north-3d.guandao6666.workers.dev）
- 支持电脑端（WASD + 鼠标视角）与手机端（触控摇杆 + 视角拖动）第一人称自由探索、校园地标传送、小地图导航与校友打卡明信片。

## 项目结构

```text
├── yonghe_north.blend           # Blender 5.3.1 成品工程（含场景、材质、天空、机位与五星红旗贴图）
├── build_campus.py              # 一键重建并渲染全校模型入口
├── config.py                    # 卫星底图坐标换算、标高与楼栋/标语配置
├── materials.py                 # PBR 材质库（含黑花岗岩、GB 12982-2004 五星红旗等）与天空光照
├── assets_common.py             # 复用建筑构件、3D 书法字、树木与校园设施原型
├── zone_gate_plaza.py           # 分区 1：北环路、正门校名石碑、门卫室、双心池与升旗广场
├── zone_main_complex.py         # 分区 2：德馨楼、永馨楼/和馨楼与教学楼组团
├── zone_sports_west.py          # 分区 3：300m 塑胶跑道、看台主席台、球场与西南建筑群
├── zone_north_living.py         # 分区 4/5：食堂、宿舍区、连廊雨棚与校园道路
├── cameras_render.py            # 预设建筑摄影机位与渲染配置
├── render_drone_video.py        # 24s 16:9 电影级航拍运镜与 EEVEE Next 视频渲染脚本
├── extract_gate_calligraphy.py  # 从校门实拍提取书法字轮廓曲线的工具脚本
├── gate_calligraphy_paths.json  # 校门“固始永和高级中学 / 姜春云题”3D 书法轮廓数据
├── export_glb.py                # 导出 Web 端 Draco 压缩 campus.glb（保留国旗自定义 UV 与贴图）
├── tests/                       # Blender 无头自动化验证脚本
└── web/                         # Three.js + Vite 交互式 3D 校园漫游网站源码
    ├── src/                     # 场景渲染、控制器、小地图、地标、明信片与材质增强
    └── public/
        ├── draco/               # 自托管 Draco WASM 解码器
        └── models/campus.glb    # 导出后的压缩 3D 校园模型
```

## 快速开始

### 1. Blender 3D 模型

直接用 **Blender 5.3.1** 打开 `yonghe_north.blend` 即可查看，或通过命令行重新生成：

```powershell
# 仅重建 yonghe_north.blend（不渲染）
& "E:\blender.exe" --background --python-exit-code 1 --python build_campus.py -- --skip-render

# 注入 16:9 航拍机位与金色天空（不渲染视频）
& "E:\blender.exe" --background --python-exit-code 1 --python render_drone_video.py -- --setup-only

# 渲染 24s 1080p 30fps 16:9 航拍 MP4
& "E:\blender.exe" --background --python-exit-code 1 --python render_drone_video.py -- --render-video
```

运行自动化检查：

```powershell
foreach ($t in Get-ChildItem tests\test_*.py) {
  & "E:\blender.exe" --background --python-exit-code 1 --python $t.FullName
}
```

### 2. Web 3D 漫游网站

```bash
# （可选）重新从 .blend 导出 campus.glb
blender --background --python-exit-code 1 --python export_glb.py

# 本地启动开发服务器
cd web
npm install
npm run dev

# 构建生产包（输出到 web/dist）
npm run build
```

## 主要特性

- **校园正门写实还原**：黑花岗岩梯形碑体 + 主门柱、真实笔迹 3D 金属书法字（“固始永和高级中学 / 姜春云题”）、红砖花池、地埋投光灯与多头玉兰宫灯。
- **标准五星红旗**：按 GB 12982-2004 比例程序化生成 `1200×800` 高清贴图并内嵌于 `.blend` 与 `campus.glb`。
- **完整北永和校园**：德馨楼天文穹顶、永馨楼/和馨楼与教学连廊、双心荷花池、300m 塑胶跑道与绿色看台/主席台、篮球排球场、餐厅宿舍区。
- **多端自由漫游**：自托管 Draco 解码，支持桌面与移动端流畅浏览与校友拍照打卡明信片。

## 开源协议

本项目代码与模型文件采用 [MIT License](LICENSE) 开源，欢迎交流与完善。校园名称与实景建筑权利归原学校所有，本项目仅作纪念与技术学习交流用途。
