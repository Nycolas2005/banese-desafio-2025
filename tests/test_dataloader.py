import pytest
import pandas as pd
import tempfile
import os
import json
import xml.etree.ElementTree as ET
from unittest.mock import patch, MagicMock

from app.services.dataloader import DataLoader, load_file


class TestDataLoader:
    """Testes para a classe DataLoader"""
    
    def setup_method(self):
        """Setup executado antes de cada teste"""
        self.dataloader = DataLoader()
        self.temp_dir = tempfile.mkdtemp()
    
    def teardown_method(self):
        """Cleanup executado após cada teste"""
        # Limpar arquivos temporários
        import shutil
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)
    
    def create_test_csv(self, filename="test.csv"):
        """Cria um arquivo CSV de teste"""
        filepath = os.path.join(self.temp_dir, filename)
        data = {
            'empresa': ['Empresa A', 'Empresa B', 'Empresa C'],
            'receita': [1000000, 2000000, 1500000],
            'divida': [500000, 800000, 600000],
            'setor': ['Tecnologia', 'Varejo', 'Serviços'],
            'rating': ['A', 'BBB', 'AA']
        }
        df = pd.DataFrame(data)
        df.to_csv(filepath, index=False)
        return filepath
    
    def create_test_json(self, filename="test.json"):
        """Cria um arquivo JSON de teste"""
        filepath = os.path.join(self.temp_dir, filename)
        data = [
            {'empresa': 'Empresa A', 'receita': 1000000, 'divida': 500000, 'setor': 'Tecnologia', 'rating': 'A'},
            {'empresa': 'Empresa B', 'receita': 2000000, 'divida': 800000, 'setor': 'Varejo', 'rating': 'BBB'},
            {'empresa': 'Empresa C', 'receita': 1500000, 'divida': 600000, 'setor': 'Serviços', 'rating': 'AA'}
        ]
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return filepath
    
    def create_test_xml(self, filename="test.xml"):
        """Cria um arquivo XML de teste"""
        filepath = os.path.join(self.temp_dir, filename)
        root = ET.Element("empresas")
        
        empresas_data = [
            {'empresa': 'Empresa A', 'receita': '1000000', 'divida': '500000', 'setor': 'Tecnologia', 'rating': 'A'},
            {'empresa': 'Empresa B', 'receita': '2000000', 'divida': '800000', 'setor': 'Varejo', 'rating': 'BBB'},
            {'empresa': 'Empresa C', 'receita': '1500000', 'divida': '600000', 'setor': 'Serviços', 'rating': 'AA'}
        ]
        
        for emp_data in empresas_data:
            empresa = ET.SubElement(root, "empresa")
            for key, value in emp_data.items():
                elem = ET.SubElement(empresa, key)
                elem.text = str(value)
        
        tree = ET.ElementTree(root)
        tree.write(filepath, encoding='utf-8', xml_declaration=True)
        return filepath
    
    def test_load_csv_file(self):
        """Testa carregamento de arquivo CSV"""
        filepath = self.create_test_csv()
        
        result = self.dataloader.load_file(filepath)
        
        assert isinstance(result, pd.DataFrame)
        assert len(result) == 3
        assert 'empresa' in result.columns
        assert 'receita' in result.columns
        assert result.iloc[0]['empresa'] == 'Empresa A'
    
    def test_load_json_file(self):
        """Testa carregamento de arquivo JSON"""
        filepath = self.create_test_json()
        
        result = self.dataloader.load_file(filepath)
        
        assert isinstance(result, pd.DataFrame)
        assert len(result) == 3
        assert 'empresa' in result.columns
        assert result.iloc[0]['empresa'] == 'Empresa A'
    
    def test_load_xml_file(self):
        """Testa carregamento de arquivo XML"""
        filepath = self.create_test_xml()
        
        result = self.dataloader.load_file(filepath)
        
        assert isinstance(result, pd.DataFrame)
        assert len(result) == 3
        assert 'empresa' in result.columns
    
    def test_load_nonexistent_file(self):
        """Testa carregamento de arquivo inexistente"""
        with pytest.raises(FileNotFoundError):
            self.dataloader.load_file("arquivo_inexistente.csv")
    
    def test_load_unsupported_format(self):
        """Testa carregamento de formato não suportado"""
        filepath = os.path.join(self.temp_dir, "test.txt")
        with open(filepath, 'w') as f:
            f.write("conteúdo de teste")
        
        with pytest.raises(ValueError, match="Formato de arquivo não suportado"):
            self.dataloader.load_file(filepath)
    
    def test_validate_data_valid(self):
        """Testa validação de dados válidos"""
        filepath = self.create_test_csv()
        df = self.dataloader.load_file(filepath)
        
        is_valid, errors = self.dataloader.validate_data(df)
        
        assert is_valid is True
        assert len(errors) == 0
    
    def test_validate_data_missing_columns(self):
        """Testa validação com colunas obrigatórias faltando"""
        df = pd.DataFrame({
            'empresa': ['Empresa A'],
            'receita': [1000000]
            # Faltando 'divida'
        })
        
        is_valid, errors = self.dataloader.validate_data(df)
        
        assert is_valid is False
        assert any('divida' in error for error in errors)
    
    def test_validate_data_negative_values(self):
        """Testa validação com valores negativos"""
        df = pd.DataFrame({
            'empresa': ['Empresa A'],
            'receita': [-1000000],  # Valor negativo
            'divida': [500000]
        })
        
        is_valid, errors = self.dataloader.validate_data(df)
        
        assert is_valid is False
        assert any('negativo' in error.lower() for error in errors)
    
    def test_clean_data(self):
        """Testa limpeza de dados"""
        df = pd.DataFrame({
            'empresa': ['Empresa A', '', 'Empresa C'],
            'receita': [1000000, None, 1500000],
            'divida': [500000, 800000, 600000]
        })
        
        cleaned_df = self.dataloader.clean_data(df)
        
        # Deve remover linhas com valores nulos/vazios em colunas críticas
        assert len(cleaned_df) == 2
        assert 'Empresa A' in cleaned_df['empresa'].values
        assert 'Empresa C' in cleaned_df['empresa'].values
    
    def test_generate_summary(self):
        """Testa geração de resumo dos dados"""
        filepath = self.create_test_csv()
        df = self.dataloader.load_file(filepath)
        
        summary = self.dataloader.generate_summary(df)
        
        assert 'total_records' in summary
        assert 'columns' in summary
        assert 'data_types' in summary
        assert summary['total_records'] == 3
        assert 'empresa' in summary['columns']
    
    def test_process_file_complete_workflow(self):
        """Testa o fluxo completo de processamento de arquivo"""
        filepath = self.create_test_csv()
        
        result = self.dataloader.process_file(filepath)
        
        assert 'status' in result
        assert 'data' in result
        assert 'summary' in result
        assert result['status'] == 'success'
        assert isinstance(result['data'], pd.DataFrame)
        assert result['summary']['total_records'] == 3


class TestLoadFileFunction:
    """Testes para a função load_file (wrapper)"""
    
    def test_load_file_wrapper(self):
        """Testa se a função wrapper funciona corretamente"""
        with patch('app.services.dataloader.DataLoader') as mock_dataloader:
            mock_instance = MagicMock()
            mock_dataloader.return_value = mock_instance
            mock_instance.load_file.return_value = pd.DataFrame({'test': [1, 2, 3]})
            
            result = load_file("test.csv")
            
            mock_dataloader.assert_called_once()
            mock_instance.load_file.assert_called_once_with("test.csv")
            assert isinstance(result, pd.DataFrame)


if __name__ == "__main__":
    pytest.main([__file__])