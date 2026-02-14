-- ============================================================================
-- PostgreSQL Row-Level Security (RLS) - Setup Script
-- ============================================================================
-- 
-- Este script configura Row-Level Security (RLS) no PostgreSQL para garantir
-- que mesmo com SQL injection ou acesso direto ao banco, os dados serão
-- filtrados de acordo com as permissões do usuário.
-- 
-- LGPD Compliance: RLS garante auditoria e controle de acesso em nível de banco.
--
-- Autor: Equipe Santander Data Engineering
-- Data: 2026-02-13
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 1. CRIAR ROLES NO POSTGRESQL (espelham roles Python)
-- ----------------------------------------------------------------------------

-- Limpar roles existentes (apenas em desenvolvimento)
-- DROP ROLE IF EXISTS admin_role;
-- DROP ROLE IF EXISTS data_engineer_role;
-- DROP ROLE IF EXISTS analyst_role;
-- DROP ROLE IF EXISTS viewer_role;

-- Criar roles
CREATE ROLE admin_role;
CREATE ROLE data_engineer_role;
CREATE ROLE analyst_role;
CREATE ROLE viewer_role;

COMMENT ON ROLE admin_role IS 'Administradores - acesso total ao sistema';
COMMENT ON ROLE data_engineer_role IS 'Engenheiros de dados - read bronze, write silver/gold';
COMMENT ON ROLE analyst_role IS 'Analistas - read-only silver/gold';
COMMENT ON ROLE viewer_role IS 'Visualizadores - read-only gold apenas';

-- ----------------------------------------------------------------------------
-- 2. ATIVAR RLS NAS TABELAS SENSÍVEIS
-- ----------------------------------------------------------------------------

-- Tabela Silver (dados processados)
ALTER TABLE IF EXISTS silver.stock_prices ENABLE ROW LEVEL SECURITY;

-- Tabela com informações de clientes (exemplo - ajustar conforme seu schema)
-- ALTER TABLE IF EXISTS silver.customer_data ENABLE ROW LEVEL SECURITY;

-- Tabela Bronze (dados brutos)
-- Bronze geralmente não precisa RLS pois apenas data engineers acessam
-- Mas podemos habilitar para garantir que analysts/viewers não vejam
ALTER TABLE IF EXISTS bronze.raw_stock_data ENABLE ROW LEVEL SECURITY;

-- ----------------------------------------------------------------------------
-- 3. CRIAR POLÍTICAS RLS PARA CADA ROLE
-- ----------------------------------------------------------------------------

-- ====================================
-- ADMIN ROLE - Acesso total
-- ====================================

CREATE POLICY admin_policy_silver ON silver.stock_prices
    FOR ALL
    TO admin_role
    USING (true)  -- Sem restrições (acesso total)
    WITH CHECK (true);

CREATE POLICY admin_policy_bronze ON bronze.raw_stock_data
    FOR ALL
    TO admin_role
    USING (true)
    WITH CHECK (true);

COMMENT ON POLICY admin_policy_silver ON silver.stock_prices IS 
    'Admins têm acesso total à camada Silver';

-- ====================================
-- DATA ENGINEER ROLE - Read bronze, Write silver/gold
-- ====================================

-- Leitura total em bronze
CREATE POLICY engineer_read_bronze ON bronze.raw_stock_data
    FOR SELECT
    TO data_engineer_role
    USING (true);  -- Podem ler tudo

-- Leitura e escrita em silver
CREATE POLICY engineer_rw_silver ON silver.stock_prices
    FOR ALL EXCEPT DELETE  -- Não podem deletar
    TO data_engineer_role
    USING (true)
    WITH CHECK (true);

COMMENT ON POLICY engineer_read_bronze ON bronze.raw_stock_data IS 
    'Engineers podem ler todos os dados bronze';
COMMENT ON POLICY engineer_rw_silver ON silver.stock_prices IS 
    'Engineers podem ler/escrever (não deletar) em silver';

-- ====================================
-- ANALYST ROLE - Read-only silver/gold
-- ====================================

-- Somente leitura em silver
CREATE POLICY analyst_read_silver ON silver.stock_prices
    FOR SELECT
    TO analyst_role
    USING (true);  -- Podem ler tudo em silver

-- Exemplo: Filtrar apenas dados brasileiros (ações B3)
-- CREATE POLICY analyst_read_silver_br ON silver.stock_prices
--     FOR SELECT
--     TO analyst_role
--     USING (ticker LIKE '%.SA');  -- Apenas ações B3 (ex: PETR4.SA)

COMMENT ON POLICY analyst_read_silver ON silver.stock_prices IS 
    'Analysts têm read-only em silver';

-- ====================================
-- VIEWER ROLE - Read-only gold apenas
-- ====================================

-- Viewers NÃO têm acesso a silver.stock_prices (não criar policy)
-- Eles só acessam tabelas gold (agregações públicas)

-- Exemplo: se tivesse tabela gold
-- CREATE POLICY viewer_read_gold ON gold.market_summary
--     FOR SELECT
--     TO viewer_role
--     USING (true);

-- ====================================
-- POLÍTICA PADRÃO: DENY ALL
-- ====================================

-- Qualquer usuário sem policy apropriada é bloqueado por padrão
-- Isso é o comportamento nativo do RLS

-- ----------------------------------------------------------------------------
-- 4. CONFIGURAR AUDIT TRIGGER (opcional - complementa audit_logger.py)
-- ----------------------------------------------------------------------------

-- Criar função de audit trigger
CREATE OR REPLACE FUNCTION audit_trigger_function()
RETURNS TRIGGER AS $$
BEGIN
    -- Inserir log na tabela de auditoria
    INSERT INTO audit_logs (
        user_id,
        username,
        action,
        resource,
        timestamp,
        success,
        details
    ) VALUES (
        current_user,  -- Role PostgreSQL atual
        current_user,
        TG_OP,  -- INSERT, UPDATE, DELETE, SELECT
        TG_TABLE_SCHEMA || '.' || TG_TABLE_NAME,
        NOW(),
        TRUE,
        jsonb_build_object(
            'table', TG_TABLE_NAME,
            'operation', TG_OP,
            'row_id', COALESCE(NEW.id, OLD.id)
        )::text
    );
    
    RETURN COALESCE(NEW, OLD);
END;
$$ LANGUAGE plpgsql;

-- Aplicar trigger em tabelas sensíveis
CREATE TRIGGER audit_trigger_silver_stock_prices
    AFTER INSERT OR UPDATE OR DELETE ON silver.stock_prices
    FOR EACH ROW
    EXECUTE FUNCTION audit_trigger_function();

-- ----------------------------------------------------------------------------
-- 5. CRIAR USUÁRIOS REAIS E ASSOCIAR A ROLES (exemplo)
-- ----------------------------------------------------------------------------

-- Em produção, criar usuários reais para cada pessoa/serviço
-- CREATE USER maria_silva WITH PASSWORD 'senha_segura';
-- GRANT analyst_role TO maria_silva;
-- GRANT CONNECT ON DATABASE sua_database TO maria_silva;
-- GRANT USAGE ON SCHEMA silver TO maria_silva;
-- GRANT SELECT ON silver.stock_prices TO maria_silva;

-- CREATE USER joao_santos WITH PASSWORD 'senha_segura';
-- GRANT data_engineer_role TO joao_santos;
-- GRANT CONNECT ON DATABASE sua_database TO joao_santos;
-- GRANT USAGE ON SCHEMA bronze, silver, gold TO joao_santos;

-- ----------------------------------------------------------------------------
-- 6. TESTES DE VALIDAÇÃO
-- ----------------------------------------------------------------------------

-- Testar como analyst (deve funcionar)
-- SET ROLE analyst_role;
-- SELECT COUNT(*) FROM silver.stock_prices;  -- OK
-- DELETE FROM silver.stock_prices WHERE id = 1;  -- ERRO (sem permissão)
-- RESET ROLE;

-- Testar como viewer (deve falhar para silver)
-- SET ROLE viewer_role;
-- SELECT COUNT(*) FROM silver.stock_prices;  -- ERRO (sem policy)
-- RESET ROLE;

-- ----------------------------------------------------------------------------
-- 7. QUERIES ÚTEIS DE ADMINISTRAÇÃO
-- ----------------------------------------------------------------------------

-- Ver todas as policies
-- SELECT schemaname, tablename, policyname, roles, cmd, qual
-- FROM pg_policies
-- WHERE schemaname IN ('bronze', 'silver', 'gold')
-- ORDER BY tablename, policyname;

-- Ver roles e seus membros
-- SELECT r.rolname, m.rolname AS member
-- FROM pg_roles r
-- LEFT JOIN pg_auth_members ON r.oid = pg_auth_members.roleid
-- LEFT JOIN pg_roles m ON pg_auth_members.member = m.oid
-- WHERE r.rolname LIKE '%_role'
-- ORDER BY r.rolname;

-- Verificar RLS ativo
-- SELECT schemaname, tablename, rowsecurity
-- FROM pg_tables
-- WHERE schemaname IN ('bronze', 'silver', 'gold')
-- ORDER BY schemaname, tablename;

-- ============================================================================
-- FIM DO SCRIPT
-- ============================================================================
