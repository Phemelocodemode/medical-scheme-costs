{% macro region(col='province') %}case when {{ col }} in ('Gauteng', 'Western Cape', 'KwaZulu-Natal') then {{ col }} else 'Other provinces' end{% endmacro %}
