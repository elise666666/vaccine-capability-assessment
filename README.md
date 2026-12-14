# 疫苗企业快速研发能力测评 V1.6

基于 V1.5 的完整静态站点更新包。免费托管于 GitHub Pages，不需要 Render、Python 服务或 API 密钥。

## 1. 本次更新

- 首页：采用 1672 × 941 像素的生物医药插画，保留疫苗瓶、病毒、细胞及抗体，去除 DNA 双螺旋；WebP 压缩以减少加载体积。背景为艺术示意，并非真实体内实验影像。
- 连续粒子：Canvas 2D 逐帧绘制蓝橙微光，使用随时间平滑变化的速度场，随机初始位置和方向。速度参数 `SPEED = 0.25`，相对于代码中的基准速度降为四分之一（约 1.75–4 像素/秒）；不使用固定帧 GIF，避免放慢 GIF 后出现停顿。
- 生物结构：WebGL 对插画的病毒、细胞和抗体局部施加轻微的图像形变，产生漂浮、呼吸感；不是独立的三维模型或真实细胞运动模拟。疫苗瓶区域基本保持静止。WebGL 不可用时保留高清静态背景和 Canvas 粒子。
- 动画只在首页运行；进入答题或报告时淡出并停止，切回首页恢复。可手动暂停，遵循操作系统减少动态效果设置，切换到后台标签页也停止绘制。小屏幕自动减少粒子数量。
- 保留 V1.5 已有功能：五档圆点自测、精准评估、六类分型、4轴和14轴能力雷达图、四种对标基准、SHAP贡献、缓动柱形、联合改善模拟及打印报告。`engine.js` 与 V1.5 字节一致。

## 2. 文件结构

```text
vaccine-capability-assessment/
├── index.html            # 完整页面、界面和报告
├── engine.js             # 原固定参照评价引擎
├── home-animation.js     # 新增：首页动画
├── biomedical-bg.webp    # 新增：高清无DNA背景
├── .nojekyll             # 静态发布配置
└── README.md             # 本说明
```

所有文件均在压缩包根目录。原仓库中的 Python 代码、CSV 及其他文件不必删除。

## 3. 上传更新

1. 解压 ZIP。确保能看到 `.nojekyll`（Windows 中可能需要启用显示隐藏文件）；它是空文件，不是文件夹。
2. 打开 https://github.com/elise666666/vaccine-capability-assessment/upload/main ，将解压后的六个文件直接上传到仓库根目录，覆盖同名文件。不要上传整个 ZIP，也不要创建新的子目录。
3. 点击 **Commit changes**，提交至 `main`。
4. 保持 Settings → Pages → Deploy from a branch → `main` → `/(root)`。不需要 Custom domain。
5. 在 https://github.com/elise666666/vaccine-capability-assessment/actions 确认最新 `pages build and deployment` 成功。
6. 打开 https://elise666666.github.io/vaccine-capability-assessment/ ，Windows 按 Ctrl+F5 强制刷新，确认右上角显示 V1.6。

## 4. 验收清单

- 首页背景能显示疫苗、病毒与细胞；粒子慢速连续漂浮；暂停按钮有效。
- 快速自测、精准评估页面均不显示动画背景。
- 云南沃森示例应显示综合得分 38.55/100、敏感追赶型、参考名次 22/30。
- 报告中四种对标切换、14项指标详情、联合改善模拟、打印功能与上一版一致。
- 移动端检查可读性、滚动及触摸；低性能设备可以暂停背景动画。

## 5. 后续维护

`home-animation.js` 顶部的 `SPEED` 控制速度，越小越慢；`resize()` 中的 `count` 控制粒子数量。`index.html` 中的 V1.6 CSS 控制背景遮罩和磨砂卡片透明度。所有资源以相对路径读取，无第三方 CDN。

原研究固定参照矩阵、CRITIC 权重、TOPSIS、SHAP 及蒙特卡洛排序计算保持不变。历史论文抽样序列尚未完全复现的限制也保持不变。作答数据在浏览器内即时计算，不上传至服务端。本次不改变学术计算口径。

若需回退，使用 GitHub 历史提交恢复原 V1.5 的 `index.html`；多出的背景资源不会被原页面调用。
