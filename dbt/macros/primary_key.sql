{% macro primary_key(column) %}
do $$ begin
if not exists (select 1 from pg_constraint where conrelid = '{{ this }}'::regclass and contype = 'p') then
alter table {{ this }} add primary key ({{ column }});
end if;
end $$
{% endmacro %}
