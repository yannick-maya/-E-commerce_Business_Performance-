-- ============================================================================
-- 01b_normalise.sql  —  run AFTER loading the CSVs, BEFORE any analysis query.
--
-- C11 — sentinel normalisation.
-- The Maven Fuzzy Factory extract writes missing UTM / referer fields as the
-- literal four-character text 'NULL' rather than as an empty field.
--
-- Verified counts in the raw extracts:
--   utm_source    = 'NULL'  ->  83,328 sessions (direct traffic)
--   utm_campaign  = 'NULL'  ->  83,328 sessions
--   utm_content   = 'NULL'  ->  83,328 sessions
--   http_referer  = 'NULL'  ->  39,917 sessions
--
-- Without this step 'NULL' is loaded as a traffic source, COALESCE(utm_source,
-- 'direct') never fires, and the channel table reports a phantom fifth
-- channel. Converting the sentinel to a real NULL restores the intended
-- semantics. No rows are added or removed.
-- ============================================================================

UPDATE website_sessions
   SET utm_source   = NULLIF(utm_source,   'NULL'),
       utm_campaign = NULLIF(utm_campaign, 'NULL'),
       utm_content  = NULLIF(utm_content,  'NULL'),
       http_referer = NULLIF(http_referer, 'NULL');

-- Control: expect 3 real sources + NULL (direct), and 83,328 NULL campaigns
-- SELECT COALESCE(utm_source, '(null / direct)') AS source, COUNT(*)
--   FROM website_sessions GROUP BY 1 ORDER BY 2 DESC;
