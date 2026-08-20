# Panasonic Cross Reference API

根据其他厂商的 Part Number 查询 Panasonic 推荐的对应产品。

数据来源：<https://industrial.panasonic.com/ww/cross-search/model>

## 启动

```bash
docker compose up -d --build
```

Swagger UI：<http://localhost:8020/docs>

Dify 专用 OpenAPI：<http://host.docker.internal:8020/dify-openapi.json>

## 单个查询

```bash
curl -X POST http://localhost:8020/query \
  -H "Content-Type: application/json" \
  -d '{"part_number":"NFG0QHB542HS2"}'
```

## 批量查询

```bash
curl -X POST http://localhost:8020/query_batch \
  -H "Content-Type: application/json" \
  -d '{"part_numbers":["NFG0QHB542HS2","TCJB226M025R0100E"]}'
```

返回字段包括：

- 输入 Part Number
- Panasonic Part Number
- Product Name
- 产品详情 URL
- Catalog / Data sheet URL
- Comment
- 原始检索结果 URL

## Dify

- Swagger：`dify/panasonic-cross-search-openapi.yaml`
- Chatflow DSL：`dify/panasonic-cross-search-chatflow.yml`

先将 Swagger 导入 Dify，创建“Panasonic 产品交叉检索”自定义工具；它包含以下两个操作：

- `query_panasonic_cross_reference`：单个 Part Number 查询
- `query_panasonic_cross_reference_batch`：多个 Part Number 批量查询

Chatflow DSL 会根据用户输入的 Part Number 数量自动分支，并直接调用对应的自定义工具节点。当前 DSL 已绑定本地 Dify 实例中安装的工具 Provider；导入其他 Dify 实例时，如 Provider ID 不同，需要在画布中重新选择一次对应工具。
