class ConnectEvent:
	def __init__(self) -> None:
		pass


class CommentEvent:
	def __init__(self, username: str, comment: str) -> None:
		self.username = username
		self.comment = comment
