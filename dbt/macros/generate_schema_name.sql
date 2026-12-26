{# Use the schema names as written (marts), not dbt's default prefix (staging_marts). #}
{% macro generate_schema_name(custom_schema_name, node) -%}
    {{ custom_schema_name or target.schema }}
{%- endmacro %}
