# GitHub 开源项目筛选方案

## 目标

为笔试题第二题建立 GitHub 开源项目候选池。第一阶段只做客观采集和明显排除，不判断是否“创新型”、不判断开发者是否华人、不判断年龄段。最终创新性和开发者背景由人工基于候选表再判断。

## 时间范围

固定以 2026-06-16 为截止日，最近三个月为：

```text
2026-03-16 至 2026-06-16
```

## 候选项目类型

只保留 A、B 两类。

### A 类：近三个月新建项目，当前 Stars >= 1000

使用 GitHub Search API 在全 GitHub 范围搜索。

筛选条件：

- `created_at` 在 `2026-03-16..2026-06-16`
- `stargazers_count >= 1000`
- 非 fork
- 非 archived

查询口径类似：

```text
stars:>=1000 created:2026-03-16..2026-06-16 fork:false archived:false
```

### B 类：发布时间较早，但近三个月新增 Stars >= 1000

使用 GitHub 官方 stargazers API 获取 `starred_at`。

执行方式：

- 只对“当前 stars >= 1000 且最近一年创建或活跃”的候选池计算，避免全 GitHub 暴力扫描。
- 统计 `2026-03-16..2026-06-16` 内新增 star 数。
- 新增 stars >= 1000 的标为 B 类。
- B 类是补充池，用于发现老项目最近突然受到关注的情况。

## Release 时间定位

Release 时间可以通过单个仓库 API 获得，但 GitHub 不支持按首次 Release 时间做全网搜索。

因此 Release 不作为全网入口，只作为进入 A/B 候选池后的补充字段：

- `first_release_at`
- `latest_release_at`
- release 数量
- 最近 release 说明

如果一个项目仓库创建较早，但首次 Release 在近三个月内，这可以作为后续人工判断“近期正式发布”的重要依据，但程序第一阶段不靠它全网检索。

## 不使用的筛选条件

以下字段不作为入选条件：

- `updated_at`
- `pushed_at`
- 最近 commit 时间

这些只能说明项目活跃，不能说明项目是近三个月出现或突然受关注。它们可以保留为参考字段。

## 明显排除项

程序阶段只去掉明显不符合题意的项目：

- awesome list
- 资源汇总、导航、bookmark list
- 教程、课程、学习笔记
- prompt 合集
- 论文列表
- template / boilerplate
- 纯 fork
- archived 仓库
- 只有 README 或几乎无代码的仓库

不做主观创新性判断。App、工具、框架、基础设施、技术项目、工作流项目都先保留。

## 项目采集字段

每个候选项目至少保存：

- `candidate_type`：A 或 B
- `repo_name`
- `full_name`
- `github_url`
- `description`
- `readme_text`
- `readme_summary_zh`
- `current_stars`
- `stars_added_3m`
- `repo_created_at`
- `first_release_at`
- `latest_release_at`
- `time_basis`
- `forks_count`
- `watchers_count`
- `open_issues_count`
- `primary_language`
- `languages`
- `topics`
- `license`
- `homepage`
- `is_fork`
- `is_archived`
- `is_template`
- `pushed_at`
- `updated_at`
- `external_links`
- `exclusion_flag`
- `exclusion_reason`

## README 中文总结

程序需要快速阅读 README，输出中文中性总结，不判断创新性。

推荐总结口径：

```text
该项目是一个用于 X 的开源工具/框架/应用，主要提供 A、B、C 功能，面向 Y 用户或 Z 场景。
```

避免使用：

- 创新性强
- 有投资价值
- 领先/颠覆
- 适合入选
- 开发者是华人
- 开发者年龄判断

## 开发者信息采集

只采集 GitHub 上能获得的信息。

采集对象：

- owner
- top contributors，建议先取前 5 个

字段：

- `username`
- `profile_url`
- `name`
- `bio`
- `company`
- `location`
- `email`
- `blog`
- `twitter_username`
- `followers`
- `following`
- `public_repos`
- `account_created_at`
- `organizations`
- `contributions_to_repo`

第一阶段不主动爬 X、Facebook、YouTube、微信公众号、小红书、B 站等站外正文，只保存 GitHub profile、README、homepage 中出现的外部链接，供后续人工判断。

## 输出文件

建议输出：

- `outputs/github_candidates_A.csv`
- `outputs/github_candidates_B.csv`
- `outputs/github_candidates_full.json`
- `outputs/excluded_repos.csv`

CSV 用于人工筛选；JSON 保留完整结构化信息，方便后续继续分析。

## GitHub Token

脚本从环境变量读取 token：

```powershell
$env:GITHUB_TOKEN="你的 token"
```

不要把 token 写进代码，不要提交到文件里。

## 后续人工判断

第一阶段完成后，再迭代 prompt 判断：

- 是否属于创新型项目
- 是否排除教程/资源类边界项目
- 主要开发者是否华人
- 主要开发者是否能覆盖 90 后、95 后、00 后
- 是否有足够信息写 200 字以内 profile

## 协作约定

每当用户要求“总结前面的内容作为开发依据”时，需要把总结内容保存成 Markdown 文件，方便后续在项目中恢复上下文。
