{%- for item in list_1 %}
* пункт {{ item.value }}
  {%- for nested in list_2 %}
  * вложение {{ nested.value }}
  {%- endfor %}
{%- endfor %}

{% params %}
params:
  type: object
  properties:
    list_1:
      type: sql
      query: |
        select column1 as value
        from (values(1),(2)) x
    list_2:
      type: sql
      query: |
        select *
        from (
          select column1 as key, column2 as value
          from (values(1,'1.1'),(1,'1.2'),(2,'2.1')) x
        ) x where x.key = @list_1.value
{% endparams %}