# Cluster similar stories — optional MVP feature

from typing import List, Dict
import logging
from sklearn.cluster import DBSCAN
import numpy as np


class Clusterer:
    """Cluster similar stories together"""
    
    def __init__(self, eps: float = 0.5, min_samples: int = 2):
        self.logger = logging.getLogger(__name__)
        self.eps = eps
        self.min_samples = min_samples
    
    def cluster_by_embeddings(self, articles: List[Dict]) -> List[List[Dict]]:
        """Cluster articles based on embeddings"""
        
        if not articles or len(articles) < self.min_samples:
            return [[article] for article in articles]
        
        try:
            # Extract embeddings
            embeddings = np.array([article.get('embedding', []) for article in articles])
            
            # Skip if no embeddings
            if embeddings.size == 0:
                return [[article] for article in articles]
            
            # Perform clustering
            clustering = DBSCAN(eps=self.eps, min_samples=self.min_samples).fit(embeddings)
            labels = clustering.labels_
            
            # Group articles by cluster
            clusters = {}
            for idx, label in enumerate(labels):
                if label not in clusters:
                    clusters[label] = []
                clusters[label].append(articles[idx])
            
            return list(clusters.values())
        
        except Exception as e:
            self.logger.error(f"Error clustering articles: {e}")
            return [[article] for article in articles]
    
    def cluster_by_keywords(self, articles: List[Dict], keywords: List[str]) -> Dict[str, List[Dict]]:
        """Cluster articles by keywords"""
        clusters = {}
        
        for keyword in keywords:
            clusters[keyword] = []
        
        unclustered = []
        
        for article in articles:
            title_lower = article.get('title', '').lower()
            summary_lower = article.get('summary', '').lower()
            
            found = False
            for keyword in keywords:
                if keyword.lower() in title_lower or keyword.lower() in summary_lower:
                    clusters[keyword].append(article)
                    found = True
                    break
            
            if not found:
                unclustered.append(article)
        
        clusters['other'] = unclustered
        return clusters
