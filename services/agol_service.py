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
    
    def get_all_feature_layers_with_services(self, filters: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Get all feature layers and the services they belong to with optional filters
        
        Args:
            filters: Dictionary containing filter options
        
        Returns:
            Dictionary containing feature layers and their associated services
        """
        if filters is None:
            filters = {}
            
        try:
            # Build search query based on filters
            item_types = filters.get('item_types', [])
            # If no item types specified, default to all common types
            if not item_types:
                item_types = ['Feature Service', 'Map Service', 'Image Service', 'Vector Tile Service', 'Scene Service', 'Stream Service']
            
            owners_filter = filters.get('owners', [])
            tags_filter = filters.get('tags', [])
            
            # Search for services based on item types
            all_services = []
            for item_type in item_types:
                query_parts = []
                
                # Handle multiple owners
                if owners_filter:
                    if len(owners_filter) == 1:
                        query_parts.append(f'owner:{owners_filter[0]}')
                    else:
                        owner_query = ' OR '.join([f'owner:{owner}' for owner in owners_filter])
                        query_parts.append(f'({owner_query})')
                
                # Handle multiple tags
                if tags_filter:
                    if len(tags_filter) == 1:
                        query_parts.append(f'tags:"{tags_filter[0]}"')
                    else:
                        tag_query = ' OR '.join([f'tags:"{tag}"' for tag in tags_filter])
                        query_parts.append(f'({tag_query})')
                    
                query = ' AND '.join(query_parts) if query_parts else ""
                
                services = self.gis.content.search(
                    query=query, 
                    item_type=item_type,
                    max_items=filters.get('max_items', 1000),
                    outside_org=False
                )
                all_services.extend(services)
            
            layers_data = {
                'feature_layers': [],
                'services': [],
                'summary': {
                    'total_services': 0,
                    'total_layers': 0
                }
            }
            
            # Filter geometry types if specified
            geometry_filter = filters.get('geometry_types', [])
            
            for service in all_services:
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
                    
                    # Process feature layers
                    for layer in feature_layer_collection.layers:
                        geometry_type = layer.properties.get('geometryType', 'Unknown')
                        
                        # Apply geometry filter if specified
                        if geometry_filter and geometry_type not in geometry_filter:
                            continue
                            
                        layer_info = {
                            'id': layer.properties.id,
                            'name': layer.properties.name,
                            'url': layer.url,
                            'geometry_type': geometry_type,
                            'feature_count': self._get_feature_count(layer),
                            'service_id': service.id,
                            'service_title': service.title,
                            'item_type': service.type,
                            'layer_type': 'Feature Layer'
                        }
                        
                        service_info['layers'].append(layer_info)
                        layers_data['feature_layers'].append(layer_info)
                    
                    # Process tables if they exist
                    if hasattr(feature_layer_collection, 'tables') and feature_layer_collection.tables:
                        for table in feature_layer_collection.tables:
                            table_info = {
                                'id': table.properties.id,
                                'name': table.properties.name,
                                'url': table.url,
                                'geometry_type': 'Table',
                                'feature_count': self._get_feature_count(table),
                                'service_id': service.id,
                                'service_title': service.title,
                                'item_type': service.type,
                                'layer_type': 'Table'
                            }
                            
                            service_info['layers'].append(table_info)
                            layers_data['feature_layers'].append(table_info)
                    
                    layers_data['services'].append(service_info)
                    
                except Exception as e:
                    self.logger.warning(f"Could not access layers for service {service.title}: {str(e)}")
                    continue
            
            layers_data['summary']['total_services'] = len(layers_data['services'])
            layers_data['summary']['total_layers'] = len(layers_data['feature_layers'])
            
            # Count tables vs feature layers for summary
            table_count = sum(1 for layer in layers_data['feature_layers'] if layer.get('geometry_type') == 'Table')
            feature_layer_count = layers_data['summary']['total_layers'] - table_count
            
            layers_data['summary']['total_feature_layers'] = feature_layer_count
            layers_data['summary']['total_tables'] = table_count
            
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
    
    def get_available_owners(self) -> List[str]:
        """
        Get list of users in the organization who own content
        
        Returns:
            List of usernames
        """
        try:
            # Get organization users
            users = self.gis.users.search(max_users=100)
            return sorted([user.username for user in users])
        except Exception as e:
            self.logger.error(f"Error getting organization users: {str(e)}")
            return []
    
    def get_common_tags(self) -> List[str]:
        """
        Get common tags from organization content
        
        Returns:
            List of common tags
        """
        try:
            # Search for recent content to get tag ideas
            recent_items = self.gis.content.search(
                query="", 
                max_items=200,
                outside_org=False
            )
            
            tag_counts = {}
            for item in recent_items:
                if hasattr(item, 'tags') and item.tags:
                    for tag in item.tags:
                        tag_counts[tag] = tag_counts.get(tag, 0) + 1
            
            # Return most common tags (minimum 2 occurrences)
            common_tags = [tag for tag, count in tag_counts.items() if count >= 2]
            return sorted(common_tags)[:50]  # Limit to top 50
            
        except Exception as e:
            self.logger.error(f"Error getting common tags: {str(e)}")
            # Return default common tags
            return [
                'basemap', 'transportation', 'boundaries', 'environment', 'imagery',
                'demographics', 'elevation', 'planning', 'utilities', 'emergency',
                'health', 'education', 'recreation', 'economy', 'government'
            ]