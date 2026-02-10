"""
Observability Stack: CloudWatch Logs, Alarms, and Dashboards
"""

from aws_cdk import CfnOutput, Duration, Stack
from aws_cdk import aws_cloudwatch as cloudwatch
from aws_cdk import aws_cloudwatch_actions as cw_actions
from aws_cdk import aws_logs as logs
from aws_cdk import aws_sns as sns
from constructs import Construct

from config import InfraConfig


class ObservabilityStack(Stack):
    """CloudWatch monitoring and logging stack"""

    def __init__(self, scope: Construct, construct_id: str, config: InfraConfig, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        self.config = config

        # Create SNS topic for alarms
        self.alarm_topic = sns.Topic(
            self,
            "AlarmTopic",
            topic_name=config.get_resource_name("alarms"),
            display_name="Research RAG Infrastructure Alarms",
        )

        # Reference existing log groups (or create if they don't exist)
        app_log_group_name = f"/aws/{config.project_name}/{config.environment}/application"
        infra_log_group_name = f"/aws/{config.project_name}/{config.environment}/infrastructure"

        # Import existing log groups instead of creating new ones
        # This prevents conflicts if log groups already exist
        self.application_log_group = logs.LogGroup.from_log_group_name(
            self,
            "ApplicationLogGroup",
            log_group_name=app_log_group_name,
        )

        self.infrastructure_log_group = logs.LogGroup.from_log_group_name(
            self,
            "InfrastructureLogGroup",
            log_group_name=infra_log_group_name,
        )

        # Create CloudWatch Dashboard
        self.dashboard = cloudwatch.Dashboard(
            self,
            "Dashboard",
            dashboard_name=config.get_resource_name("dashboard"),
        )

        # Add widgets to dashboard
        self._create_dashboard_widgets()

        # Outputs
        CfnOutput(
            self,
            "AlarmTopicArn",
            value=self.alarm_topic.topic_arn,
            description="SNS topic ARN for alarms",
            export_name=f"{config.get_stack_name('observability')}-alarm-topic-arn",
        )

        CfnOutput(
            self,
            "DashboardURL",
            value=(
                f"https://console.aws.amazon.com/cloudwatch/home?"
                f"region={self.region}#dashboards:name={self.dashboard.dashboard_name}"
            ),
            description="CloudWatch Dashboard URL",
            export_name=f"{config.get_stack_name('observability')}-dashboard-url",
        )

    def _create_dashboard_widgets(self) -> None:
        """Create CloudWatch dashboard widgets"""

        # Title widget
        self.dashboard.add_widgets(
            cloudwatch.TextWidget(
                markdown=(
                    f"# {self.config.project_name.upper()} - "
                    f"{self.config.environment.upper()} Environment\n\n"
                    f"Infrastructure monitoring dashboard"
                ),
                width=24,
                height=2,
            )
        )

        # Add placeholder metrics (will be populated when services are created)
        self.dashboard.add_widgets(
            cloudwatch.TextWidget(
                markdown="## Service Health\n\n"
                "Metrics will appear here once services are deployed:\n"
                "- RDS CPU and connections\n"
                "- OpenSearch cluster health\n"
                "- MWAA DAG execution metrics\n"
                "- Bedrock API usage",
                width=24,
                height=4,
            )
        )

    def create_rds_alarms(self, db_instance_id: str) -> None:
        """Create CloudWatch alarms for RDS"""

        # CPU utilization alarm
        cpu_alarm = cloudwatch.Alarm(
            self,
            "RDSCPUAlarm",
            alarm_name=self.config.get_resource_name("rds-cpu-alarm"),
            metric=cloudwatch.Metric(
                namespace="AWS/RDS",
                metric_name="CPUUtilization",
                dimensions_map={"DBInstanceIdentifier": db_instance_id},
                statistic="Average",
                period=Duration.minutes(5),
            ),
            threshold=80,
            evaluation_periods=2,
            comparison_operator=cloudwatch.ComparisonOperator.GREATER_THAN_THRESHOLD,
        )
        cpu_alarm.add_alarm_action(cw_actions.SnsAction(self.alarm_topic))

        # Free storage space alarm
        storage_alarm = cloudwatch.Alarm(
            self,
            "RDSStorageAlarm",
            alarm_name=self.config.get_resource_name("rds-storage-alarm"),
            metric=cloudwatch.Metric(
                namespace="AWS/RDS",
                metric_name="FreeStorageSpace",
                dimensions_map={"DBInstanceIdentifier": db_instance_id},
                statistic="Average",
                period=Duration.minutes(5),
            ),
            threshold=2 * 1024 * 1024 * 1024,  # 2 GB in bytes
            evaluation_periods=1,
            comparison_operator=cloudwatch.ComparisonOperator.LESS_THAN_THRESHOLD,
        )
        storage_alarm.add_alarm_action(cw_actions.SnsAction(self.alarm_topic))

    def create_opensearch_alarms(self, domain_name: str) -> None:
        """Create CloudWatch alarms for OpenSearch"""

        # Cluster status alarm
        cluster_alarm = cloudwatch.Alarm(
            self,
            "OpenSearchClusterAlarm",
            alarm_name=self.config.get_resource_name("opensearch-cluster-alarm"),
            metric=cloudwatch.Metric(
                namespace="AWS/ES",
                metric_name="ClusterStatus.red",
                dimensions_map={"DomainName": domain_name, "ClientId": self.account},
                statistic="Maximum",
                period=Duration.minutes(1),
            ),
            threshold=1,
            evaluation_periods=1,
            comparison_operator=cloudwatch.ComparisonOperator.GREATER_THAN_OR_EQUAL_TO_THRESHOLD,
        )
        cluster_alarm.add_alarm_action(cw_actions.SnsAction(self.alarm_topic))
