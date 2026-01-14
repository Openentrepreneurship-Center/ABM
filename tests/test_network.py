"""
네트워크 시스템 테스트
"""

import pytest
import numpy as np

from sim.network import CollaborationNetwork, create_network
from sim.config import NetworkConfig


class TestCollaborationNetwork:
    """협업 네트워크 테스트"""
    
    def test_erdos_renyi_creation(self):
        """Erdos-Renyi 네트워크 생성"""
        config = NetworkConfig(type="erdos_renyi", er_p=0.3)
        rng = np.random.default_rng(42)
        
        network = CollaborationNetwork(20, config, rng)
        
        stats = network.get_network_stats()
        assert stats["num_nodes"] == 20
        assert stats["num_edges"] > 0
    
    def test_watts_strogatz_creation(self):
        """Watts-Strogatz 네트워크 생성"""
        config = NetworkConfig(type="watts_strogatz", ws_k=4, ws_beta=0.3)
        rng = np.random.default_rng(42)
        
        network = CollaborationNetwork(20, config, rng)
        
        stats = network.get_network_stats()
        assert stats["num_nodes"] == 20
        assert stats["avg_clustering"] > 0  # Small world 특성
    
    def test_barabasi_albert_creation(self):
        """Barabasi-Albert 네트워크 생성"""
        config = NetworkConfig(type="barabasi_albert", ba_m=2)
        rng = np.random.default_rng(42)
        
        network = CollaborationNetwork(20, config, rng)
        
        stats = network.get_network_stats()
        assert stats["num_nodes"] == 20
        assert stats["is_connected"]
    
    def test_org_hierarchy_creation(self):
        """조직 계층 네트워크 생성"""
        config = NetworkConfig(
            type="org_hierarchy",
            org_teams=3,
            org_team_size=5,
            org_inter_team_prob=0.1
        )
        rng = np.random.default_rng(42)
        
        network = CollaborationNetwork(15, config, rng)
        
        # 팀 정보 확인
        for i in range(15):
            team = network.get_team(i)
            assert team is not None
    
    def test_edge_weights(self):
        """엣지 가중치 확인"""
        config = NetworkConfig(
            type="erdos_renyi",
            er_p=0.5,
            trust_weight_mean=0.5,
            latency_mean=0.3
        )
        rng = np.random.default_rng(42)
        
        network = CollaborationNetwork(10, config, rng)
        
        for dev in range(10):
            neighbors = network.get_neighbors(dev)
            for neighbor in neighbors:
                trust = network.get_trust(dev, neighbor)
                latency = network.get_latency(dev, neighbor)
                
                assert 0 <= trust <= 1
                assert 0 <= latency <= 1
    
    def test_get_neighbors(self):
        """이웃 조회"""
        config = NetworkConfig(type="watts_strogatz", ws_k=4, ws_beta=0.1)
        rng = np.random.default_rng(42)
        
        network = CollaborationNetwork(10, config, rng)
        
        neighbors = network.get_neighbors(0)
        
        assert isinstance(neighbors, list)
        assert 0 not in neighbors  # 자기 자신 제외
    
    def test_trust_update(self):
        """신뢰도 업데이트"""
        config = NetworkConfig(type="erdos_renyi", er_p=0.8)
        rng = np.random.default_rng(42)
        
        network = CollaborationNetwork(5, config, rng)
        
        # 연결된 엣지 찾기
        for i in range(5):
            neighbors = network.get_neighbors(i)
            if neighbors:
                neighbor = neighbors[0]
                
                old_trust = network.get_trust(i, neighbor)
                network.update_trust(i, neighbor, 0.1)
                new_trust = network.get_trust(i, neighbor)
                
                assert new_trust > old_trust or new_trust == 1.0
                break
    
    def test_best_helper_selection(self):
        """최적 도움 제공자 선택"""
        config = NetworkConfig(type="watts_strogatz", ws_k=4, ws_beta=0.1)
        rng = np.random.default_rng(42)
        
        network = CollaborationNetwork(10, config, rng)
        
        skill_scores = {i: np.random.random() for i in range(10)}
        availability = {i: True for i in range(10)}
        
        helper = network.get_best_helper(0, skill_scores, availability)
        
        if helper is not None:
            assert helper != 0
            assert helper in network.get_neighbors(0)

