-- ============================================================================
-- 01b_normalise.sql  —  run AFTER loading the CSVs, BEFORE any analysis query.
--
-- C11 — sentinel normalisation. See sql/postgres/01b_normalise.sql for the
-- full explanation and verified counts. Identical logic, MySQL syntax.
-- ============================================================================

USE maven_fuzzy_factory;

UPDATE website_sessions
   SET utm_source   = NULLIF(utm_source,   'NULL'),
       utm_campaign = NULLIF(utm_campaign, 'NULL'),
       utm_content  = NULLIF(utm_content,  'NULL'),
       http_referer = NULLIF(http_referer, 'NULL');

-- Control: expect 3 real sources + NULL (direct), and 83,328 NULL campaigns
-- SELECT COALESCE(utm_source, '(null / direct)') AS source, COUNT(*)
--   FROM website_sessions GROUP BY 1 ORDER BY 2 DESC;
