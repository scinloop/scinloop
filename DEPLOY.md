# 部署 scinloop 的 GitHub Profile README

## 发布

1. 用 `scinloop` 登录 GitHub，[创建同名公开仓库](https://github.com/new)，仓库名填写 `scinloop`。下方命令适用于空仓库，创建时保持 README、许可证和 Git 忽略模板选项未勾选。
2. 解压 ZIP，在终端进入解压出的 `scinloop-profile` 目录，执行以下命令。需要有该仓库的 Git 推送权限。

   ```bash
   git init -b main
   git add README.md DEPLOY.md assets scripts .github
   git commit -m "Add GitHub profile README"
   git remote add origin https://github.com/scinloop/scinloop.git
   git push -u origin main
   ```

   如果同名仓库已有提交，先克隆该仓库，再把交付文件合并进去。保留现有历史，确认原有 README 和本项目内容如何合并后正常提交推送。
3. 打开 [scinloop 的个人主页](https://github.com/scinloop)。确认展示页已出现，并通过系统或浏览器的颜色偏好分别检查深色和浅色。图片使用 GitHub 文档示例中的 `prefers-color-scheme`，遵循浏览器报告的配色偏好。
4. 打开仓库的 **Actions → Refresh profile assets → Run workflow**，选择默认分支运行一次。定时任务每天在北京时间 09:23 触发，GitHub 可能延后执行。仓库的 Actions 策略需允许工作流写入内容。如果分支规则不允许机器人直接推送，可在本地生成并经正常审查流程提交。 [GitHub Profile README 文档](https://docs.github.com/en/account-and-profile/how-tos/profile-customization/managing-your-profile-readme) · [Actions 定时运行文档](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule)

## 本地更新

使用 Python 3.9 或更新版本，生成器只用 Python 标准库。

```bash
python3 scripts/generate.py                # 联网获取数据，重新生成全部图片
python3 scripts/generate.py --design-only  # 离线重建 Banner 与打字动画
```

- 在 `README.md` 编辑项目、技术栈和科研内容。在 `scripts/generate.py` 编辑动画文案 `TAGLINE` 和配色 `PALETTES`，然后重新生成图片。动画尊重系统的减少动态效果设置。可直接用浏览器打开任一 SVG 检查。
- 贡献图读取 GitHub 匿名访问可见的日历，取最新 365 个连续日期。颜色来自 GitHub 日历的 0–4 级贡献强度，柱高按每日贡献数做对数缩放。启用了匿名私有贡献展示的账号，公开日历也可能含这些匿名计数。
- 统计卡统计账号拥有的公开仓库（含 Fork）、账号拥有的公开非 Fork 仓库的星标总和、关注者数，以及同一日历窗口的贡献合计。提交、PR、合并 PR 和 Issue 用 GitHub 搜索 API 统计公开索引中由该账号创建的记录。语言卡按自有公开非 Fork 仓库的 GitHub Linguist 字节数汇总，展示前五种语言和其他语言的占比。工作流提供内置 `GITHUB_TOKEN` 给 REST API，贡献日历始终匿名抓取。
- 贡献日历来自 GitHub 页面 HTML。若其结构变化，生成器会报错，工作流会保留上一次成功提交的资源。修复 `CalendarParser` 后重新运行即可。Actions 只在图片有变化时提交。
- 科研区目前只列可查的课程实验与公开 Notebook。公开主页中的 `nuist` 字段不足以确认当前院校或身份。添加个人 ORCID、论文 DOI、实验室主页等内容时，使用本人确认且可公开的链接。

## 技术栈图标

原版 SVG 来自 [Skill Icons](https://github.com/tandpfun/skill-icons/tree/7f7e691e71aec64e8354bf697835e009d1ad80f8)，随仓库保存在 `assets/skill-icons/`。有深浅两个版本的图标通过 `<picture>` 切换，原站使用单一版本的图标沿用原版。Jupyter Notebook 在 README 的科研与实验部分介绍。
