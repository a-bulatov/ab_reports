| Ключ | Значение |
|---|---|
{%- for row in data %}
| {{ row.key }} | {{ row.value }} |
{%- endfor %}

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
            type: integer
            title: Ключ
          value:
            type: string
            title: Значение
{% endparams %}