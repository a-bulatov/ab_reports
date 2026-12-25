| Ключ | Значение |
|---|---|
{%- for row in data %}
| {{ row.key }} | {{ row.value }} |
{%- endfor %}

{% set axis = data | chartdata("value+title","-title") | log %}
```mermaid
xychart
    title "График"
    x-axis [ {{ axis.key }} ]
    y-axis "Ключи" 0 --> {{ axis.MAX.value }}
    line "Значения" [ {{ axis.value }} ]
```

{% params %}
params:
  type: object
  properties:
    data:
      type: sql
      query: |
        select column1 "key", column2 "value", column3 "title"
        from (values
        ('A', 10, null::varchar),
        ('B', 20, 'Перед падением'),
        ('C', 8, null),
        ('D', 26, 'После падения')
        ) x
suffix: pdf
{% endparams %}