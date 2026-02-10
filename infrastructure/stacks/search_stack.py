"""
Search Stack: Amazon OpenSearch Serverless Collection
"""

import json

from aws_cdk import CfnOutput, Stack
from aws_cdk import aws_iam as iam
from aws_cdk import aws_opensearchserverless as opensearchserverless
from constructs import Construct

from config import InfraConfig


class SearchStack(Stack):
    """OpenSearch Serverless collection stack for vector search"""

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        config: InfraConfig,
        mwaa_execution_role: iam.Role,
        **kwargs,
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        self.config = config
        collection_name = config.get_resource_name("vector-search")

        # Encryption policy (required for serverless)
        encryption_policy = opensearchserverless.CfnSecurityPolicy(
            self,
            "EncryptionPolicy",
            name=f"{collection_name}-encryption",
            type="encryption",
            policy=json.dumps(
                {
                    "Rules": [
                        {
                            "ResourceType": "collection",
                            "Resource": [f"collection/{collection_name}"],
                        }
                    ],
                    "AWSOwnedKey": True,
                }
            ),
        )

        # Network policy (public access for simplicity in dev)
        network_policy = opensearchserverless.CfnSecurityPolicy(
            self,
            "NetworkPolicy",
            name=f"{collection_name}-network",
            type="network",
            policy=json.dumps(
                [
                    {
                        "Rules": [
                            {
                                "ResourceType": "collection",
                                "Resource": [f"collection/{collection_name}"],
                            },
                            {
                                "ResourceType": "dashboard",
                                "Resource": [f"collection/{collection_name}"],
                            },
                        ],
                        "AllowFromPublic": True,
                    }
                ]
            ),
        )

        # Create the serverless collection (vector search type)
        self.collection = opensearchserverless.CfnCollection(
            self,
            "VectorCollection",
            name=collection_name,
            type="VECTORSEARCH",  # Optimized for vector embeddings
            description=f"Vector search collection for {config.project_name} RAG system",
        )

        # Dependencies
        self.collection.add_dependency(encryption_policy)
        self.collection.add_dependency(network_policy)

        # Data access policy - grant MWAA execution role access
        data_access_policy = opensearchserverless.CfnAccessPolicy(
            self,
            "DataAccessPolicy",
            name=f"{collection_name}-access",
            type="data",
            policy=json.dumps(
                [
                    {
                        "Rules": [
                            {
                                "ResourceType": "collection",
                                "Resource": [f"collection/{collection_name}"],
                                "Permission": [
                                    "aoss:CreateCollectionItems",
                                    "aoss:DeleteCollectionItems",
                                    "aoss:UpdateCollectionItems",
                                    "aoss:DescribeCollectionItems",
                                ],
                            },
                            {
                                "ResourceType": "index",
                                "Resource": [f"index/{collection_name}/*"],
                                "Permission": [
                                    "aoss:CreateIndex",
                                    "aoss:DeleteIndex",
                                    "aoss:UpdateIndex",
                                    "aoss:DescribeIndex",
                                    "aoss:ReadDocument",
                                    "aoss:WriteDocument",
                                ],
                            },
                        ],
                        "Principal": [
                            mwaa_execution_role.role_arn,
                            f"arn:aws:iam::{self.account}:root",  # Account root for admin access
                        ],
                    }
                ]
            ),
        )

        data_access_policy.add_dependency(self.collection)

        # Outputs
        CfnOutput(
            self,
            "OpenSearchCollectionEndpoint",
            value=self.collection.attr_collection_endpoint,
            description="OpenSearch Serverless collection endpoint",
            export_name=f"{config.get_stack_name('search')}-endpoint",
        )

        CfnOutput(
            self,
            "OpenSearchDashboardsURL",
            value=self.collection.attr_dashboard_endpoint,
            description="OpenSearch Serverless Dashboards URL",
            export_name=f"{config.get_stack_name('search')}-dashboards-url",
        )

        CfnOutput(
            self,
            "OpenSearchCollectionArn",
            value=self.collection.attr_arn,
            description="OpenSearch Serverless collection ARN",
            export_name=f"{config.get_stack_name('search')}-arn",
        )

        CfnOutput(
            self,
            "OpenSearchCollectionId",
            value=self.collection.attr_id,
            description="OpenSearch Serverless collection ID",
            export_name=f"{config.get_stack_name('search')}-id",
        )
