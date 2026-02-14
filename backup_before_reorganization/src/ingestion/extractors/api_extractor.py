"""
Generic REST API Extractor
===========================

Extrai dados de APIs REST genéricas com:
- Pagination handling
- Rate limiting
- Retry with exponential backoff
- Authentication (API key, Bearer token, Basic auth)

Autor: Equipe Santander Data Engineering
"""

import pandas as pd
import requests
from typing import Dict, Any, Optional, List
import time
from datetime import datetime

from . import BaseExtractor, ExtractionError, SourceType, ExtractorFactory


class APIExtractor(BaseExtractor):
    """
    Extrator genérico de APIs REST.
    
    Config:
        base_url (str): URL base da API
        endpoint (str): Endpoint específico (ex: "/api/v1/stocks")
        
        # Authentication
        auth_type (str): "api_key", "bearer", "basic", ou None
        api_key (str): API key (para auth_type="api_key")
        api_key_header (str): Nome do header (default: "X-API-Key")
        bearer_token (str): Bearer token
        username (str): Username (para basic auth)
        password (str): Password (para basic auth)
        
        # Pagination
        pagination (bool): Habilita paginação (default: False)
        pagination_type (str): "offset", "page", ou "cursor"
        page_param (str): Nome do parâmetro de página (default: "page")
        page_size_param (str): Nome do param de tamanho (default: "limit")
        page_size (int): Tamanho da página (default: 100)
        
        # Rate limiting
        rate_limit (int): Requests por segundo (default: 10)
        
        # Retry
        max_retries (int): Máximo de tentativas (default: 3)
        retry_delay (int): Delay entre retries em segundos (default: 2)
        
        # Query params
        params (dict): Query parameters adicionais
        
    Example:
        >>> config = {
        ...     "base_url": "https://api.example.com",
        ...     "endpoint": "/v1/stocks",
        ...     "auth_type": "api_key",
        ...     "api_key": "your-api-key",
        ...     "pagination": True,
        ...     "pagination_type": "page",
        ...     "page_size": 100,
        ...     "params": {"ticker": "PETR4"}
        ... }
        >>> extractor = APIExtractor(config)
        >>> df = extractor.extract()
    """
    
    def validate_config(self) -> None:
        """Valida configuração"""
        if "base_url" not in self.config:
            raise ValueError("Config 'base_url' é obrigatório")
        
        if "endpoint" not in self.config:
            raise ValueError("Config 'endpoint' é obrigatório")
        
        auth_type = self.config.get("auth_type")
        if auth_type:
            if auth_type not in ["api_key", "bearer", "basic"]:
                raise ValueError(
                    f"auth_type '{auth_type}' inválido. "
                    "Opções: 'api_key', 'bearer', 'basic'"
                )
    
    def extract(self) -> pd.DataFrame:
        """
        Extrai dados da API.
        
        Returns:
            DataFrame com dados extraídos
            
        Raises:
            ExtractionError: Em caso de falha
        """
        try:
            if self.config.get("pagination", False):
                data = self._extract_paginated()
            else:
                data = self._extract_single_request()
            
            if not data:
                return pd.DataFrame()
            
            df = pd.DataFrame(data)
            return df
        
        except Exception as e:
            raise ExtractionError(f"Falha ao extrair de API: {str(e)}")
    
    def _extract_single_request(self) -> List[Dict]:
        """Extração sem paginação (single request)"""
        url = self._build_url()
        headers = self._build_headers()
        params = self.config.get("params", {})
        
        response = self._make_request(url, headers, params)
        
        return self._parse_response(response)
    
    def _extract_paginated(self) -> List[Dict]:
        """Extração com paginação"""
        pagination_type = self.config.get("pagination_type", "page")
        
        if pagination_type == "page":
            return self._extract_page_pagination()
        elif pagination_type == "offset":
            return self._extract_offset_pagination()
        elif pagination_type == "cursor":
            return self._extract_cursor_pagination()
        else:
            raise ValueError(f"Pagination type '{pagination_type}' não suportado")
    
    def _extract_page_pagination(self) -> List[Dict]:
        """Paginação baseada em número de página"""
        all_data = []
        page = 1
        page_param = self.config.get("page_param", "page")
        page_size_param = self.config.get("page_size_param", "limit")
        page_size = self.config.get("page_size", 100)
        
        url = self._build_url()
        headers = self._build_headers()
        base_params = self.config.get("params", {})
        
        while True:
            # Add pagination params
            params = base_params.copy()
            params[page_param] = page
            params[page_size_param] = page_size
            
            # Rate limiting
            self._apply_rate_limit()
            
            response = self._make_request(url, headers, params)
            data = self._parse_response(response)
            
            if not data:
                break
            
            all_data.extend(data)
            
            # Check if last page
            if len(data) < page_size:
                break
            
            page += 1
        
        return all_data
    
    def _extract_offset_pagination(self) -> List[Dict]:
        """Paginação baseada em offset"""
        all_data = []
        offset = 0
        page_size = self.config.get("page_size", 100)
        
        url = self._build_url()
        headers = self._build_headers()
        base_params = self.config.get("params", {})
        
        while True:
            params = base_params.copy()
            params["offset"] = offset
            params["limit"] = page_size
            
            self._apply_rate_limit()
            
            response = self._make_request(url, headers, params)
            data = self._parse_response(response)
            
            if not data:
                break
            
            all_data.extend(data)
            
            if len(data) < page_size:
                break
            
            offset += page_size
        
        return all_data
    
    def _extract_cursor_pagination(self) -> List[Dict]:
        """Paginação baseada em cursor"""
        all_data = []
        cursor = None
        
        url = self._build_url()
        headers = self._build_headers()
        base_params = self.config.get("params", {})
        
        while True:
            params = base_params.copy()
            if cursor:
                params["cursor"] = cursor
            
            self._apply_rate_limit()
            
            response = self._make_request(url, headers, params)
            response_json = response.json()
            
            data = response_json.get("data", [])
            if not data:
                break
            
            all_data.extend(data)
            
            # Get next cursor
            cursor = response_json.get("next_cursor")
            if not cursor:
                break
        
        return all_data
    
    def _build_url(self) -> str:
        """Constrói URL completa"""
        base_url = self.config["base_url"]
        endpoint = self.config["endpoint"]
        
        if base_url.endswith("/"):
            base_url = base_url[:-1]
        
        if not endpoint.startswith("/"):
            endpoint = "/" + endpoint
        
        return base_url + endpoint
    
    def _build_headers(self) -> Dict[str, str]:
        """Constrói headers HTTP"""
        headers = {
            "User-Agent": "SantanderDataPlatform/1.0",
            "Accept": "application/json"
        }
        
        auth_type = self.config.get("auth_type")
        
        if auth_type == "api_key":
            header_name = self.config.get("api_key_header", "X-API-Key")
            headers[header_name] = self.config["api_key"]
        
        elif auth_type == "bearer":
            headers["Authorization"] = f"Bearer {self.config['bearer_token']}"
        
        return headers
    
    def _make_request(
        self,
        url: str,
        headers: Dict[str, str],
        params: Dict[str, Any]
    ) -> requests.Response:
        """
        Faz request HTTP com retry.
        
        Returns:
            Response object
            
        Raises:
            ExtractionError: Se todas as tentativas falharem
        """
        max_retries = self.config.get("max_retries", 3)
        retry_delay = self.config.get("retry_delay", 2)
        
        auth = None
        if self.config.get("auth_type") == "basic":
            auth = (self.config["username"], self.config["password"])
        
        for attempt in range(max_retries):
            try:
                response = requests.get(
                    url,
                    headers=headers,
                    params=params,
                    auth=auth,
                    timeout=30
                )
                
                response.raise_for_status()
                return response
            
            except requests.RequestException as e:
                if attempt == max_retries - 1:
                    raise ExtractionError(f"Request falhou após {max_retries} tentativas: {e}")
                
                # Exponential backoff
                wait_time = retry_delay * (2 ** attempt)
                time.sleep(wait_time)
        
        raise ExtractionError("Falha ao fazer request")
    
    def _parse_response(self, response: requests.Response) -> List[Dict]:
        """
        Parse response JSON.
        
        Returns:
            Lista de dicts com os dados
        """
        data = response.json()
        
        # Handle different response formats
        if isinstance(data, list):
            return data
        
        if isinstance(data, dict):
            # Common formats: {"data": [...]}
            if "data" in data:
                return data["data"]
            
            # Some APIs wrap in "results"
            if "results" in data:
                return data["results"]
            
            # Single object response
            return [data]
        
        return []
    
    def _apply_rate_limit(self) -> None:
        """Aplica rate limiting"""
        rate_limit = self.config.get("rate_limit", 10)
        
        if rate_limit > 0:
            delay = 1.0 / rate_limit
            time.sleep(delay)
    
    def get_metadata(self) -> Dict[str, Any]:
        """Retorna metadados"""
        metadata = super().get_metadata()
        
        metadata.update({
            "source_type": "API",
            "base_url": self.config["base_url"],
            "endpoint": self.config["endpoint"],
            "pagination": self.config.get("pagination", False)
        })
        
        return metadata


# Register na factory
ExtractorFactory.register(SourceType.API, APIExtractor)
