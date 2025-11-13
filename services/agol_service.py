from arcgis.gis import GIS
from arcgis.features import FeatureLayerCollection
import logging
from typing import List, Dict, Any

#https://github.com/Esri/arcgis-python-api/issues/2164
import urllib3 # imported here just to disable_warnings
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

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
    
    def find_consuming_applications(self, layer_url: str, app_type: str = 'Web Map') -> Dict[str, Any]:
        """
        Find applications (Web Maps and Experience Builder apps) that consume a specific layer/table
        
        Args:
            layer_url: The URL of the layer/table to search for
            app_type: Type of application to search for (currently only 'Web Map' is supported)
        
        Returns:
            Dictionary containing consuming applications and their details
        """
        try:
            # Search for both Web Map and Experience items
            consuming_apps = []
            
            # Search for Web Maps
            #Also returns experience builder apps, instant apps
            web_map_items = self.gis.content.search(
                query='type:"Web Map"',
                max_items=1000,
                outside_org=False
            )
            
            story_map_items = self.gis.content.search(
                query='type:"StoryMap"',
                max_items=1000,
                outside_org=False
            )
            
            dashboard_items = self.gis.content.search(
                query='type:"Dashboard"',
                max_items=1000,
                outside_org=False
            )
            
            experience_builder_items = self.gis.content.search(
                query='type:"Web Experience"',
                max_items=1000,
                outside_org=False
            )
            
            search_results = web_map_items + story_map_items + dashboard_items + experience_builder_items
            
            for item in search_results:
                try:
                    if self._check_if_consumes_layer(item, layer_url):
                        # Map the item type to a user-friendly name
                        app_type = self._get_app_type_name(item.type)
                        
                        app_info = {
                            'id': item.id,
                            'title': item.title,
                            'type': app_type,
                            'owner': item.owner,
                            'url': item.homepage if hasattr(item, 'homepage') else None,
                            'created': str(item.created) if hasattr(item, 'created') else None,
                            'modified': str(item.modified) if hasattr(item, 'modified') else None,
                            'description': item.description if hasattr(item, 'description') else None,
                        }
                        consuming_apps.append(app_info)
                except Exception as e:
                    self.logger.warning(f"Error checking item {item.title}: {str(e)}")
                    continue
            
            return {
                'consuming_applications': consuming_apps,
                'total_consumers': len(consuming_apps),
                'app_type': 'Web Map and Experience',
                'layer_url': layer_url
            }
            
        except Exception as e:
            self.logger.error(f"Error finding consuming applications: {str(e)}")
            raise
    
    def _check_if_consumes_layer(self, item, layer_url: str) -> bool:
        """
        Check if an application item consumes the specified layer
        
        Args:
            item: ArcGIS item object
            layer_url: The layer URL to search for
        
        Returns:
            True if the item consumes the layer, False otherwise
        """
        try:
            # Get the item's data
            item_data = item.get_data()
            
            if item_data is None:
                return False
            
            # Convert to string to search through
            data_str = str(item_data).lower()
            layer_url_lower = layer_url.lower()
            
            # Extract the base service URL (without layer ID)
            # e.g., "https://services7.arcgis.com/FeatureService/0" -> "https://services7.arcgis.com/FeatureService"
            base_service_url = self._get_base_service_url(layer_url_lower)
            
            # Check if layer URL appears in the item data
            if layer_url_lower in data_str:
                return True
            
            # Also check if base service URL appears in the item data
            if base_service_url and base_service_url in data_str:
                return True
            
            # For Web Maps, check the operationalLayers and baseMap layers
            if item.type == 'Web Map' and isinstance(item_data, dict):
                operational_layers = item_data.get('operationalLayers', [])
                for layer in operational_layers:
                    if isinstance(layer, dict) and 'url' in layer:
                        layer_url_in_item = layer['url'].lower()
                        # Check for exact layer URL match (not just base service)
                        if layer_url_in_item == layer_url_lower:
                            return True
                        # Also check if exact match with trailing slash
                        if layer_url_in_item == layer_url_lower + '/' or layer_url_lower == layer_url_in_item + '/':
                            return True
                
                # Also check basemap layers
                basemap = item_data.get('baseMap', {})
                if isinstance(basemap, dict):
                    base_layers = basemap.get('baseMapLayers', [])
                    for layer in base_layers:
                        if isinstance(layer, dict) and 'url' in layer:
                            layer_url_in_item = layer['url'].lower()
                            if layer_url_in_item == layer_url_lower or layer_url_in_item == layer_url_lower + '/' or layer_url_lower == layer_url_in_item + '/':
                                return True
            
            # For Experience Builder apps, check the dataSources
            if item.type == 'Web Experience' and isinstance(item_data, dict):
                data_sources = item_data.get('dataSources', [])
                
                if isinstance(data_sources, dict):
                    for key, value in data_sources.items():
                        if not isinstance(value, dict):
                            continue
                        
                        ds_type = data_sources[key]['type'].upper()
                        
                        # Check FEATURE_SERVICE data sources
                        if ds_type == 'FEATURE_SERVICE':
                            ds_url = data_sources[key]['url'].lower()
                            if ds_url:
                                # Check both full URL and base service URL
                                if layer_url_lower in ds_url or (base_service_url and base_service_url in ds_url):
                                    return True
                        
                        # Check WEB_MAP data sources - need to walk through their data sources
                        elif ds_type == 'WEB_MAP':
                            try:
                                web_map_id = data_sources[key]['itemId']
                                if web_map_id:
                                    # Get the web map item and check its data sources
                                    web_map_item = self.gis.content.get(web_map_id)
                                    if web_map_item:
                                        # Recursively check if the web map consumes the layer
                                        if self._check_if_consumes_layer(web_map_item, layer_url):
                                            return True
                            except Exception as e:
                                self.logger.debug(f"Error checking WEB_MAP data source: {str(e)}")
                                continue
                            
            if item.type == 'StoryMap' and isinstance(item_data, dict):
                resources = item_data.get('resources', [])
                
                if isinstance(resources, dict):
                    for key,value in resources.items():
                        if not isinstance(value, dict):
                            continue
                        
                        try:
                            if 'data' in value:
                                if 'itemId' in value['data']:
                                    subitem = self.gis.content.get(value['data']['itemId'])
                                    if self._check_if_consumes_layer(subitem, layer_url):
                                        return True
                        except Exception as e:
                            self.logger.debug(f"Error checking StoryMap resource: {str(e)}")
                            continue
            
            if item.type == 'Dashboard' and isinstance(item_data, dict):
                
                if 'desktopView' in item_data:
                    desktop_view = item_data['desktopView']
                    
                    if 'widgets' in desktop_view and isinstance(desktop_view['widgets'], list):
                        for widget in desktop_view['widgets']:
                            if not isinstance(widget, dict):
                                continue
                            
                            if 'itemId' in widget:
                                try:
                                    subitem = self.gis.content.get(widget['itemId'])
                                    if self._check_if_consumes_layer(subitem, layer_url):
                                        return True
                                except Exception as e:
                                    self.logger.debug(f"Error checking Dashboard widget: {str(e)}")
                                    continue
                
            if item.type == 'Web Mapping Application' and isinstance(item_data, dict):
                if not isinstance(item_data['values'], dict):
                    return False
                
                if 'webmap' in item_data['values']:
                    web_map_id = item_data['values']['webmap']
                    try:
                        web_map_item = self.gis.content.get(web_map_id)
                        if self._check_if_consumes_layer(web_map_item, layer_url):
                            return True
                    except Exception as e:
                        self.logger.debug(f"Error checking Web Mapping Application webmap: {str(e)}")
                        pass
                
                if 'searcgConfiguration' in item_data['values']:
                    if 'sources' in item_data['values']['searchConfiguration']:
                        if isinstance(item_data['values']['searchConfiguration']['sources'], list):
                            sources = item_data['values']['searchConfiguration']['sources']
                            for source in sources:
                                if not isinstance(source, dict):
                                    continue 
                                if 'layer' in source and 'url' in source['layer']:
                                    source_layer_url = source['layer']['url'].lower()
                                    if (layer_url_lower in source_layer_url) or \
                                    (base_service_url and base_service_url in source_layer_url):
                                        return True
                            
            return False
        

            
        except Exception as e:
            self.logger.debug(f"Error checking layer consumption for item: {str(e)}")
            return False
    
    def _get_base_service_url(self, layer_url: str) -> str:
        """
        Extract the base service URL from a layer URL by removing the layer/table ID
        
        Args:
            layer_url: The full layer URL (e.g., "https://services7.arcgis.com/FeatureService/0")
        
        Returns:
            The base service URL (e.g., "https://services7.arcgis.com/FeatureService") or empty string if unable to extract
        """
        try:
            # Handle URLs like "https://services7.arcgis.com/path/to/FeatureServer/0"
            # by removing the trailing /ID pattern
            if layer_url:
                # Split by '/' and look for numeric ID at the end
                parts = layer_url.rstrip('/').split('/')
                if parts and parts[-1].isdigit():
                    # Remove the numeric ID and rejoin
                    return '/'.join(parts[:-1])
            return ''
        except Exception as e:
            self.logger.debug(f"Error extracting base service URL: {str(e)}")
            return ''
    
    def _get_app_type_name(self, item_type: str) -> str:
        """
        Map ArcGIS item type to user-friendly application type name
        
        Args:
            item_type: The type string from the ArcGIS item
        
        Returns:
            User-friendly application type name
        """
        # Map various ArcGIS type strings to user-friendly names
        type_mapping = {
            'Web Map': 'Web Map',
            'Web Mapping Application': 'Web Mapping Application',
            'StoryMap': 'Story Map',
            'Story Map': 'Story Map',
            'Dashboard': 'Dashboard',
            'Web Experience': 'Web Experience',
            'Experience': 'Web Experience',
        }
        
        # Return the mapped type or the original if no mapping exists
        return type_mapping.get(item_type, item_type)