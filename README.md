# 固始县永和高级中学（北永和 / 本部）Blender 3D 高精度建模工程

基于 **Blender 5.3.1 + Cycles OptiX** 构建的固始县永和高级中学（北永和校本部）高精度室外三维校园模型，空间坐标以 `z=18` 亚米级卫星底图（`0.5053 m/px`）并结合 12 张校园实拍/航拍参考图校准。

## 快速打开与使用

1. **直接打开成品工程**：在 Blender 5.3.1 中打开 `yonghe_north.blend`。
   - 场景已按功能分区组织为 6 个顶层集合：`Z1_Gate_And_Plaza`、`Z2_Main_Complex`、`Z3_Sports_And_West`、`Z4_NE_Halls`、`Z5_North_Dorms_And_Roads`、`Cameras`。
   - 预置两套物理天空光照：`World_Afternoon`（晴朗午后，默认激活）与 `World_Sunset`（金色傍晚），可在 `World Properties` 中一键切换。
   - 预置 6 个标准建筑摄影机位：`Cam_01_Aerial_South`（高空南俯瞰）、`Cam_02_Main_Gate`（正大门人视）、`Cam_03_Dexin_Plaza`（升旗广场与德馨楼）、`Cam_04_Teaching_Wings`（红砖教学楼与挑檐楼梯塔）、`Cam_05_Sports_Track`（300m 塑胶跑道与主席台）、`Cam_06_Top_Orthographic`（正交总平面图）。

2. **一键重新生成与渲染**（PowerShell）：
   ```powershell
   & "E:\blender.exe" --background --python-exit-code 1 --python build_campus.py -- --samples 96 --res 1920x1080
   ```
   仅重新生成 `.blend` 不渲染：
   ```powershell
   & "E:\blender.exe" --background --python-exit-code 1 --python build_campus.py -- --skip-render
   ```

3. **自定义楼栋名称**：编辑 `config.py` 中的 `BUILDING_NAMES` 字典后重新运行 `build_campus.py` 即可自动更新对应 3D 金字牌匾。

4. **运行全套无头自动化测试**：
   ```powershell
   foreach ($t in Get-ChildItem tests\test_*.py) {
     & "E:\blender.exe" --background --python-exit-code 1 --python $t.FullName
   }
   ```
