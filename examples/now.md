---
**Время**: {{ now }}
**БД**: {{ db }}
---
{% params %}
params:
  type: sql
  mode: ROW
  query: select now() now, current_database() db
{% endparams %}