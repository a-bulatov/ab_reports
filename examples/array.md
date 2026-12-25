| Ключ | Значение |
|---|---|
{%- for row in data %}
| {{ row.key }} | {{ row.value }} |
{%- endfor %}

{% set axis = data | chartdata | log %}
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
      type: array
      items:
        type: object
        properties:
          key:
            type: string
            title: Ключ
          value:
            type: integer
            title: Значение
      default:
        - key: A
          value: 15
        - key: B
          value: 10
        - key: C
          value: 25
suffix: pdf
{% endparams %}