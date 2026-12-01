# 测梳 · 假发造型培训梳齿牵拉复检

栾桥假发教室使用离体合成发束做训练。四位助教登记梳具借用，设备主管逐齿检查异常梳具。纸本记录原来只留最大牵拉力，卸载后的拖滞消失在记录里。前一堂课卡住的发束可能又被拿来复测，线头与梳具故障难区分。梳具处理后回到工具架时，班长也无法复查归还依据。本系统从发束批号、施力和卸载曲线追到齿位复查，给下一堂课提供可借清单和修理留档。

## 启动与权限

```sh
cp .env.example .env
docker compose up -d --build --wait
curl -s http://127.0.0.1:18387/health
docker compose exec -T backend python -m scripts.seed_demo
```

网关、API、数据库对应 18387、19387、17887，均绑定本机。查阅 `/openapi.json`。向 `POST /auth/login` 提交用户名和密码，其余请求发送返回的 Bearer 凭证。

| 用户 | 演示密码 | 工作 |
|---|---|---|
| operator | operator-hexin-demo | 登记借用、用同批初试、按规定异批复试、归还 |
| admin | admin-hexin-demo | 管理梳具、发束与参考轨迹，独立签收齿位复查 |
| viewer | viewer-hexin-demo | 查梳具库存和状态、查看轨迹和处置 |

## 14:00 假发造型练习

1. 值班助教查看宽齿梳 `C-16`，为 `SYN-A11` 发束提交 `POST /loans`。
2. 用 `POST /loans/{id}/strokes` 记录八个采样点。示例初试最大牵拉为 7.8 N，卸载两点仍为 1.9 和 2.1 N。
3. worker 将本次记录与同齿型、同材质参考比对，通过 `GET /jobs/{id}` 查看异常。工具架标记扣留。
4. 主管通过 `POST /strokes/{id}/tooth-checks` 对第 9 齿清理残留纤维并签验。须由领用者以外的管理员处理。
5. 清残丝后梳具进入 `retest`，复试必须走同齿型对照配对，避免发束本身发涩被误判成坏齿：
   - `POST /loans/{id}/control-pairings` 指定一把在架、同齿型的对照梳（如 `C-17`），以及两束同批、同规格、未使用过的新发（如 `SYN-B20` 与 `SYN-B21`，批号 `LOT-B`，须不同于原异常批 `LOT-A`）。登记与占用对照梳在同一事务提交，行锁加部分唯一索引保证先登记者作准，对照梳置为 `control`。
   - 分别向 `POST /control-pairings/{id}/test/strokes` 与 `POST /control-pairings/{id}/control/strokes` 提交待检梳、对照梳两条八点曲线，二者共用登记时冻结的同一份参考样本评分。
   - 两条曲线齐了才判定。对照梳达标时才按待检梳分数处置：达标则待检梳转 `returnable` 可归还；待检梳仍异常则继续扣留。对照梳自身异常时，待检梳保持 `retest`、释放对照梳，换一批新发重新配对，配对轮不计入每借用 6 次的诊断冲程配额。
   - 评分中断后原配对保留、对照梳维持占用，重新提交同一角色曲线即可重试，不会重复占梳。配对结果可通过 `GET /control-pairings/{id}` 或 `GET /loans/{id}` 查询，判完后对照梳自动释放回架。
6. 曲线正常后，助教使用 `POST /loans/{id}/return` 归还。若主管在异常复查发现梳齿变形，工具退役，不再入借用架。

## 计算依据

八点拉梳力数组固定为起始、四个稳态槽、一个末段槽、两个卸载槽。模型使用稳态平均、受载最大值与稳态之差、卸载平均三个特征。至少 24 条同规格名义参考构成冻结的拟合样本，使用最小协方差行列式估计稳健中心与协方差。平方马氏距离超过 14.156 判为异常。样本秩不足会阻断并保留理由。结果附参考哈希，示例使用 42 条合成曲线和固定随机种子。对照配对在登记时冻结一份参考快照（`reference_rows`），待检与对照两条曲线都对这份同一快照评分，保证配对内可比。决策只服务于教室模拟管理。

后端由 FastAPI、PostgreSQL、Redis、Nginx 和 Python worker 组成。变更 `.env` 可停用种子或调整本地连接。本地编辑可先启动 Compose 的 db、redis，再在 backend 安装依赖，运行 `uvicorn main:app` 和 `python -m core.queue_worker`。齿型、纤维、工具状态见 `backend/domain/contracts.py`、`backend/migrations` 和 `stock.py`。许可证见 LICENSE。
