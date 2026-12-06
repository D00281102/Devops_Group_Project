import os

from kafka import KafkaAdminClient
from kafka.admin import ConfigResource, ConfigResourceType, NewTopic
from kafka.errors import TopicAlreadyExistsError


def main():
    bootstrap_servers = os.environ["KAFKA_BOOTSTRAP_SERVERS"]
    partitions = int(os.environ["KAFKA_TOPIC_PARTITIONS"])
    replication_factor = int(os.environ["KAFKA_TOPIC_REPLICATION_FACTOR"])
    compact_partitions = int(os.environ["KAFKA_INTERNAL_TOPIC_PARTITIONS"])
    compact_replication_factor = int(
        os.environ["KAFKA_INTERNAL_TOPIC_REPLICATION_FACTOR"]
    )

    compact_topic_names = (
        os.environ["CONNECT_CONFIG_STORAGE_TOPIC"],
        os.environ["CONNECT_OFFSET_STORAGE_TOPIC"],
        os.environ["CONNECT_STATUS_STORAGE_TOPIC"],
    )
    topics = [
        NewTopic(
            name=os.environ["KAFKA_TOPIC"],
            num_partitions=partitions,
            replication_factor=replication_factor,
        ),
        NewTopic(
            name=os.environ["KAFKA_COMMAND_TOPIC"],
            num_partitions=partitions,
            replication_factor=replication_factor,
        ),
    ]
    topics.extend(
        NewTopic(
            name=name,
            num_partitions=compact_partitions,
            replication_factor=compact_replication_factor,
            topic_configs={"cleanup.policy": "compact"},
        )
        for name in compact_topic_names
    )

    admin = KafkaAdminClient(bootstrap_servers=bootstrap_servers)
    try:
        existing_topics = set(admin.list_topics())
        missing_topics = [
            topic for topic in topics if topic.name not in existing_topics
        ]

        if missing_topics:
            try:
                admin.create_topics(new_topics=missing_topics)
            except TopicAlreadyExistsError:
                pass

        topic_resources = [
            ConfigResource(ConfigResourceType.TOPIC, name)
            for name in compact_topic_names
        ]
        existing_configs = admin.describe_configs(topic_resources)["topic"]
        compact_topic_configs = []
        for name in compact_topic_names:
            configs = {
                key: entry["value"]
                for key, entry in existing_configs[name].items()
                if entry["config_source"] == "DYNAMIC_TOPIC_CONFIG"
                and not entry["read_only"]
                and entry["value"] is not None
            }
            configs["cleanup.policy"] = "compact"
            compact_topic_configs.append(
                ConfigResource(
                    ConfigResourceType.TOPIC,
                    name,
                    configs=configs,
                )
            )
        admin.alter_configs(compact_topic_configs)
    finally:
        admin.close()


if __name__ == "__main__":
    main()
