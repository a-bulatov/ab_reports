* ID {{ id }}
* Электронная почта {{ email }}
{% params %}
params:
  title: Адресат рассылки
  type: object
  properties:
    id:
      type: integer
      minimum: 1
      readOnly: true
    email:
      type: string
      format: email
{% endparams %}
