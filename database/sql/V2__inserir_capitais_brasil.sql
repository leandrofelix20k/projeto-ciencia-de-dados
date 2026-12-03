-- ============================================================================
-- V2: Carga inicial das 27 capitais brasileiras em dominio.tb_dim_capital
-- ============================================================================

INSERT INTO dominio.tb_dim_capital (codigo_ibge, codigo_ibge_7, nome, uf, regiao) VALUES
    -- Norte
    ('110020', '1100205', 'Porto Velho',    'RO', 'Norte'),
    ('120040', '1200401', 'Rio Branco',     'AC', 'Norte'),
    ('130260', '1302603', 'Manaus',         'AM', 'Norte'),
    ('140010', '1400100', 'Boa Vista',      'RR', 'Norte'),
    ('150140', '1501402', 'Belém',          'PA', 'Norte'),
    ('160030', '1600303', 'Macapá',         'AP', 'Norte'),
    ('172100', '1721000', 'Palmas',         'TO', 'Norte'),
    -- Nordeste
    ('211130', '2111300', 'São Luís',       'MA', 'Nordeste'),
    ('221100', '2211001', 'Teresina',       'PI', 'Nordeste'),
    ('230440', '2304400', 'Fortaleza',      'CE', 'Nordeste'),
    ('240810', '2408102', 'Natal',          'RN', 'Nordeste'),
    ('250750', '2507507', 'João Pessoa',    'PB', 'Nordeste'),
    ('261160', '2611606', 'Recife',         'PE', 'Nordeste'),
    ('270430', '2704302', 'Maceió',         'AL', 'Nordeste'),
    ('280030', '2800308', 'Aracaju',        'SE', 'Nordeste'),
    ('292740', '2927408', 'Salvador',       'BA', 'Nordeste'),
    -- Sudeste
    ('310620', '3106200', 'Belo Horizonte', 'MG', 'Sudeste'),
    ('320530', '3205309', 'Vitória',        'ES', 'Sudeste'),
    ('330455', '3304557', 'Rio de Janeiro', 'RJ', 'Sudeste'),
    ('355030', '3550308', 'São Paulo',      'SP', 'Sudeste'),
    -- Sul
    ('410690', '4106902', 'Curitiba',       'PR', 'Sul'),
    ('420540', '4205407', 'Florianópolis',  'SC', 'Sul'),
    ('431490', '4314902', 'Porto Alegre',   'RS', 'Sul'),
    -- Centro-Oeste
    ('500270', '5002704', 'Campo Grande',   'MS', 'Centro-Oeste'),
    ('510340', '5103403', 'Cuiabá',         'MT', 'Centro-Oeste'),
    ('520870', '5208707', 'Goiânia',        'GO', 'Centro-Oeste'),
    ('530010', '5300108', 'Brasília',       'DF', 'Centro-Oeste')
ON CONFLICT (codigo_ibge) DO NOTHING;
