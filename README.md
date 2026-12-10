# VPN port & subnet planner

给定要部署的套数，自动生成**不冲突**的端口和网段分配表，并检测已有规划中的重叠。

用于多套 OpenVPN + FRP  independence 部署的规划阶段，避免"端口/网段方案反复变更"这个经典坑。

## 特性

- 自动生成：OpenVPN UDP 端口、FRP bind + 代理端口、UI/mgmt/dashboard 端口
- 自动生成：每套一个不重叠的 `/24` 网段 + guest 子网
- 冲突检测：端口重复、网段重叠、管理端口误入公网段
- 输出：可读表格 / JSON / CI 友好的退出码

## 安装与使用

无第三方依赖，Python 3.8+。

```bash
# 规划 2 套（A/B），从 10.10.70.0/24 起
python3 planner.py --sets 2

# 带 legacy 一套，输出 JSON
python3 planner.py --sets 2 --legacy --json

# 只检查已有配置是否冲突
python3 planner.py --check examples/three-sets.json
```

输出示例：

```
Set      Subnet           VPN/UDP  FRP bind  FRP proxies  UI    Mgmt  Dashboard
A        10.10.71.0/24    910      920       921-925      951   953   955
B        10.10.72.0/24    911      930       931-935      952   954   956
```

## 规划约定

- 数据段 `900–949`：OpenVPN UDP 910+，FRP bind 920/930+，代理端口紧跟其后
- 管理段 `951–999`：UI 951+，mgmt 953+，dashboard 955+
- 网段从 `10.10.70.0/24` 起逐套 +1，guest 子网单独预留
- 管理段**不应**出现在防火墙放行列表

`--check` 在发现冲突时返回退出码 1，可直接接 CI。

## 文件

- `planner.py` — CLI 主程序
- `examples/three-sets.json` — 配置示例
- `.env.example` — 无敏感项，仅演示占位符约定

## License

MIT
