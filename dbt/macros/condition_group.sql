{# 0, 1 or 2 (2 or more). So few people under 20 have a condition that they all go in one group, or it would point at a person. #}
{% macro condition_group(t='') %}case when {{ t }}age_band = '0-19' then 0 else least({{ t }}conditions, 2) end{% endmacro %}
