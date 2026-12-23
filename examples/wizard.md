**P1** :  {{ p1 }}

**P2** :  {{ p2 }}

**P3** :  {{ p3 }}
  
{% params %}
params:
  type: wizard
  pages:
    - title: Первая страница
      properties:
        p1:
          type: string
          title: Параметр 1
        p2:
          type: string
          title: Параметр 2
    - title: Вторая страница
      properties:
        p1:
          type: string
          title: Копия параметра 1
        p3:
          type: string
          title: Параметр 3
{% endparams %}
