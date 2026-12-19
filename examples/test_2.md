### Пользователь
* Фамилия: {{ lastname }}
* Имя: {{ name }}
### Версия БД
{{ ver }}

{% params %}
params:
  type: object
  title: Пользователь
  properties:
    name:
      type: string
    lastname:
      type: string
      required: true
    ver:
      type: sql
      mode: ONE
      query: select version()
suffix: pdf
{% endparams %}