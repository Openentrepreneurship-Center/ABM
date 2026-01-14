"""
협업 네트워크(Interaction Graph) 시스템
개발자 간 상호작용 구조 모델링
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Dict, List, Optional, Tuple

import networkx as nx
import numpy as np

if TYPE_CHECKING:
    from sim.config import NetworkConfig


class CollaborationNetwork:
    """개발자 간 협업 네트워크"""
    
    def __init__(self, num_developers: int, config: "NetworkConfig", 
                 rng: np.random.Generator):
        self.num_developers = num_developers
        self.config = config
        self.rng = rng
        
        # 네트워크 생성
        self.graph = self._create_network()
        
        # 엣지 가중치 초기화
        self._initialize_edge_weights()
    
    def _create_network(self) -> nx.Graph:
        """네트워크 유형에 따른 그래프 생성"""
        network_type = self.config.type
        n = self.num_developers
        
        if network_type == "erdos_renyi":
            return self._create_erdos_renyi(n)
        elif network_type == "watts_strogatz":
            return self._create_watts_strogatz(n)
        elif network_type == "barabasi_albert":
            return self._create_barabasi_albert(n)
        elif network_type == "org_hierarchy":
            return self._create_org_hierarchy(n)
        else:
            raise ValueError(f"Unknown network type: {network_type}")
    
    def _create_erdos_renyi(self, n: int) -> nx.Graph:
        """Erdos-Renyi 랜덤 그래프"""
        # NetworkX 랜덤 시드 설정
        seed = int(self.rng.integers(0, 2**31))
        G = nx.erdos_renyi_graph(n, self.config.er_p, seed=seed)
        return G
    
    def _create_watts_strogatz(self, n: int) -> nx.Graph:
        """Watts-Strogatz 소규모 세계 네트워크"""
        k = min(self.config.ws_k, n - 1)  # k는 n-1보다 작아야 함
        k = max(2, k)  # 최소 2
        if k % 2 != 0:
            k -= 1  # k는 짝수여야 함
        
        seed = int(self.rng.integers(0, 2**31))
        G = nx.watts_strogatz_graph(n, k, self.config.ws_beta, seed=seed)
        return G
    
    def _create_barabasi_albert(self, n: int) -> nx.Graph:
        """Barabasi-Albert 척도 없는 네트워크"""
        m = min(self.config.ba_m, n - 1)
        seed = int(self.rng.integers(0, 2**31))
        G = nx.barabasi_albert_graph(n, m, seed=seed)
        return G
    
    def _create_org_hierarchy(self, n: int) -> nx.Graph:
        """조직 계층 기반 네트워크"""
        G = nx.Graph()
        G.add_nodes_from(range(n))
        
        # 팀 할당
        num_teams = self.config.org_teams
        team_size = self.config.org_team_size
        
        teams: Dict[int, List[int]] = {i: [] for i in range(num_teams)}
        team_leads: List[int] = []
        
        for dev_id in range(n):
            team_id = dev_id % num_teams
            teams[team_id].append(dev_id)
            
            # 첫 번째 멤버를 팀 리드로
            if len(teams[team_id]) == 1:
                team_leads.append(dev_id)
        
        # 팀 내 완전 연결
        for team_id, members in teams.items():
            for i, m1 in enumerate(members):
                for m2 in members[i+1:]:
                    G.add_edge(m1, m2, team=team_id)
        
        # 팀 간 연결 (리드 간 + 일부 랜덤)
        for i, lead1 in enumerate(team_leads):
            for lead2 in team_leads[i+1:]:
                G.add_edge(lead1, lead2, cross_team=True)
        
        # 추가 팀 간 연결
        for team1_id, team1_members in teams.items():
            for team2_id, team2_members in teams.items():
                if team1_id >= team2_id:
                    continue
                
                for m1 in team1_members:
                    for m2 in team2_members:
                        if m1 in team_leads or m2 in team_leads:
                            continue
                        if self.rng.random() < self.config.org_inter_team_prob:
                            G.add_edge(m1, m2, cross_team=True)
        
        # 노드에 팀 정보 저장
        for team_id, members in teams.items():
            for i, member in enumerate(members):
                G.nodes[member]["team"] = team_id
                G.nodes[member]["is_lead"] = (i == 0)
        
        return G
    
    def _initialize_edge_weights(self) -> None:
        """엣지 가중치 초기화"""
        for u, v in self.graph.edges():
            # Trust weight
            trust = np.clip(
                self.rng.normal(
                    self.config.trust_weight_mean,
                    self.config.trust_weight_std
                ),
                0, 1
            )
            
            # Latency
            latency = np.clip(
                self.rng.normal(
                    self.config.latency_mean,
                    self.config.latency_std
                ),
                0, 1
            )
            
            # Communication frequency (derived from trust and latency)
            comm_freq = trust * (1 - latency * 0.5)
            
            self.graph[u][v]["trust_weight"] = trust
            self.graph[u][v]["latency"] = latency
            self.graph[u][v]["comm_frequency"] = comm_freq
    
    def get_neighbors(self, developer_id: int) -> List[int]:
        """개발자의 이웃 목록"""
        if developer_id not in self.graph:
            return []
        return list(self.graph.neighbors(developer_id))
    
    def get_edge_weight(self, dev1: int, dev2: int, 
                        weight_type: str = "trust_weight") -> float:
        """두 개발자 간 엣지 가중치"""
        if not self.graph.has_edge(dev1, dev2):
            return 0.0
        return self.graph[dev1][dev2].get(weight_type, 0.0)
    
    def get_trust(self, dev1: int, dev2: int) -> float:
        """두 개발자 간 신뢰도"""
        return self.get_edge_weight(dev1, dev2, "trust_weight")
    
    def get_latency(self, dev1: int, dev2: int) -> float:
        """두 개발자 간 지연"""
        return self.get_edge_weight(dev1, dev2, "latency")
    
    def update_trust(self, dev1: int, dev2: int, delta: float) -> None:
        """신뢰도 업데이트"""
        if self.graph.has_edge(dev1, dev2):
            current = self.graph[dev1][dev2]["trust_weight"]
            self.graph[dev1][dev2]["trust_weight"] = np.clip(current + delta, 0, 1)
    
    def get_team(self, developer_id: int) -> Optional[int]:
        """개발자의 팀 ID"""
        if developer_id not in self.graph:
            return None
        return self.graph.nodes[developer_id].get("team")
    
    def is_team_lead(self, developer_id: int) -> bool:
        """팀 리드 여부"""
        if developer_id not in self.graph:
            return False
        return self.graph.nodes[developer_id].get("is_lead", False)
    
    def get_team_members(self, team_id: int) -> List[int]:
        """팀 멤버 목록"""
        return [
            node for node in self.graph.nodes()
            if self.graph.nodes[node].get("team") == team_id
        ]
    
    def get_best_helper(self, developer_id: int, 
                        skill_scores: Dict[int, float],
                        availability: Dict[int, bool]) -> Optional[int]:
        """가장 적합한 도움 제공자 선택"""
        neighbors = self.get_neighbors(developer_id)
        if not neighbors:
            return None
        
        candidates = []
        for neighbor in neighbors:
            if not availability.get(neighbor, True):
                continue
            
            trust = self.get_trust(developer_id, neighbor)
            skill = skill_scores.get(neighbor, 0.5)
            latency = self.get_latency(developer_id, neighbor)
            
            # 점수 계산: 신뢰도 * 스킬 * (1 - 지연)
            score = trust * skill * (1 - latency * 0.5)
            candidates.append((neighbor, score))
        
        if not candidates:
            return None
        
        # 확률적 선택 (점수에 비례)
        candidates.sort(key=lambda x: x[1], reverse=True)
        scores = np.array([c[1] for c in candidates])
        
        if scores.sum() <= 0:
            return candidates[0][0]
        
        probs = scores / scores.sum()
        idx = self.rng.choice(len(candidates), p=probs)
        return candidates[idx][0]
    
    def get_potential_reviewer(self, developer_id: int, task_module: int,
                               module_expertise: Dict[int, Dict[int, float]]) -> Optional[int]:
        """적합한 리뷰어 선택"""
        neighbors = self.get_neighbors(developer_id)
        if not neighbors:
            return None
        
        candidates = []
        for neighbor in neighbors:
            if neighbor == developer_id:
                continue
            
            trust = self.get_trust(developer_id, neighbor)
            expertise = module_expertise.get(neighbor, {}).get(task_module, 0.5)
            
            score = trust * 0.3 + expertise * 0.7
            candidates.append((neighbor, score))
        
        if not candidates:
            return None
        
        # 상위 후보 중 랜덤 선택
        candidates.sort(key=lambda x: x[1], reverse=True)
        top_k = min(3, len(candidates))
        idx = self.rng.integers(0, top_k)
        return candidates[idx][0]
    
    def get_network_stats(self) -> Dict:
        """네트워크 통계"""
        if len(self.graph) == 0:
            return {}
        
        degrees = [d for _, d in self.graph.degree()]
        
        return {
            "num_nodes": self.graph.number_of_nodes(),
            "num_edges": self.graph.number_of_edges(),
            "density": nx.density(self.graph),
            "avg_degree": np.mean(degrees) if degrees else 0,
            "avg_clustering": nx.average_clustering(self.graph),
            "is_connected": nx.is_connected(self.graph) if self.graph.number_of_nodes() > 0 else False,
            "num_components": nx.number_connected_components(self.graph),
        }
    
    def get_shortest_path_length(self, source: int, target: int) -> Optional[int]:
        """두 노드 간 최단 경로 길이"""
        try:
            return nx.shortest_path_length(self.graph, source, target)
        except (nx.NetworkXNoPath, nx.NodeNotFound):
            return None
    
    def to_adjacency_matrix(self, weight: str = "trust_weight") -> np.ndarray:
        """인접 행렬 반환"""
        return nx.to_numpy_array(self.graph, weight=weight)


def create_network(num_developers: int, config: "NetworkConfig",
                   rng: np.random.Generator) -> CollaborationNetwork:
    """네트워크 생성 팩토리 함수"""
    return CollaborationNetwork(num_developers, config, rng)

