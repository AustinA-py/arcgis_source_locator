from arcgis.gis import GIS
from arcgis.features import FeatureLayerCollection
import logging
from typing import List, Dict, Any

class AGOLService:
    def __init__(self, username: str, password: str, portal_url: str = "https://www.arcgis.com"):
        """
        Initialize connection to ArcGIS Online
        
        Args:
            username: AGOL username
            password: AGOL password
            portal_url: Portal URL (default: ArcGIS Online)
        """
        self.logger = logging.getLogger(__name__)
        try:
            self.gis = GIS(portal_url, username, password)
            self.logger.info(f"Successfully connected to {portal_url} as {username}")
        except Exception as e:
            self.logger.error(f"Failed to connect to AGOL: {str(e)}")
            raise
    
    def get_all_feature_layers_with_services(self) -> Dict[str, Any]:
        """
        Get all feature layers and the services they belong to
        
        Returns:
            Dictionary containing feature layers and their associated services
        """
        try:
            # Search for all feature services in the organization
            feature_services = self.gis.content.search(
                query="", 
                item_type="Feature Service",
                max_items=1000,
                outside_org=False
            )
            
            layers_data = {
                'feature_layers': [],
                'services': [],
                'summary': {
                    'total_services': 0,
                    'total_layers': 0
                }
            }
            
            for service in feature_services:
                try:
                    service_info = {
                        'id': service.id,
                        'title': service.title,
                        'url': service.url,
                        'owner': service.owner,
                        'created': str(service.created),
                        'modified': str(service.modified),
                        'layers': []
                    }
                    
                    # Get layers from the service
                    feature_layer_collection = FeatureLayerCollection.fromitem(service)
                    
                    for layer in feature_layer_collection.layers:
                        layer_info = {
                            'id': layer.properties.id,
                            'name': layer.properties.name,
                            'url': layer.url,
                            'geometry_type': layer.properties.get('geometryType', 'Unknown'),
                            'feature_count': self._get_feature_count(layer),
                            'service_id': service.id,
                            'service_title': service.title
                        }
                        
                        service_info['layers'].append(layer_info)
                        layers_data['feature_layers'].append(layer_info)
                    
                    layers_data['services'].append(service_info)
                    
                except Exception as e:
                    self.logger.warning(f"Could not access layers for service {service.title}: {str(e)}")
                    continue
            
            layers_data['summary']['total_services'] = len(layers_data['services'])
            layers_data['summary']['total_layers'] = len(layers_data['feature_layers'])
            
            return layers_data
            
        except Exception as e:
            self.logger.error(f"Error retrieving feature layers: {str(e)}")
            raise
    
    def _get_feature_count(self, layer) -> int:
        """
        Get the feature count for a layer
        
        Args:
            layer: Feature layer object
            
        Returns:
            Number of features in the layer
        """
        try:
            # Query to get count
            result = layer.query(return_count_only=True)
            return result
        except:
            return 0
    
    def get_organization_info(self) -> Dict[str, Any]:
        """
        Get information about the connected organization
        
        Returns:
            Dictionary with organization details
        """
        try:
            org = self.gis.properties
            return {
                'id': org.get('id'),
                'name': org.get('name'),
                'description': org.get('description'),
                'portal_name': org.get('portalName'),
                'url': org.get('url'),
                'user': self.gis.users.me.username
            }
        except Exception as e:
            self.logger.error(f"Error getting organization info: {str(e)}")
            raise