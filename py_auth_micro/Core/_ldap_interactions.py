from dataclasses import dataclass


import ldap3

from ..Config import LDAPConfig


@dataclass
class LDAPHelper:
    """A class which helps interacting with an LDAP Server

    Warning:
        While instantiating this class it will bind against the LDAP!

    Attributes:
        config (LDAPConfig): The Configuration to connect to the LDAP.
        username (str): Name of the User we want to log in with.
        password (str): Password of the user.
    """

    config: LDAPConfig
    username: str
    password: str
    _userinfo: dict

    @property
    def email(self):
        """Extracts the Users email after he sucessfully logged in (if he needs to be created in the Database)"""
        if self._userinfo.get("email", None) is None:
            return f"generated_{self.username}@{self.config.domain}"
        return self._userinfo["email"]

    def _get_user_info(self):
        server = ldap3.Server(self.config.address, use_ssl=self.config.use_ssl)
        conn = ldap3.Connection(
            server,
            f"…{self.config.domain}\\{self.username}",
            self.password,
            authentication="NTLM",
            client_strategy="SAFE_SYNC",
        )
        login_correct = conn.bind()
        if not login_correct:
            raise ValueError("could not bind with provided data")

        status, _result, response, _ = conn.search(
            "dc=swsad,dc=local",
            f"(&(objectClass=user)(sAMAccountName={self.username}))",
            "SUBTREE",
            attributes=["memberOf", "mail"],
        )

        if not status:
            raise ValueError("Abfrage war nicht erfolgreich")

        found_entry = None
        for entry in response:
            if entry.get("type", None) == "searchResEntry":
                found_entry = entry

        if found_entry is None:
            raise ValueError("Kein Eintrag gefunden")

        groups = []
        raw_groups = found_entry.get("attributes", {}).get("memberOf", [])

        for group in raw_groups:
            group = group[group.index("CN=") + 3 : group.index(",")]
            groups.append(group)

        mail = found_entry.get("attributes", {}).get("mail", None)
        if mail is not None:
            if isinstance(mail, list):
                mail = mail[0]

        self._userinfo = {"groups": groups, "email": mail}

    def __init__(self, ldap_cfg: LDAPConfig, username: str, password: str):
        self.config = ldap_cfg
        self.username = username
        self.password = password

        self._get_user_info()

    def get_groups(self) -> list:
        """This function will return a list of all relevant Groups.

        Returns:
            list: List of Usergroups
        """
        valid_groups = []
        for group in self._userinfo["groups"]:
            if group.startswith(self.config.groups_prefix):
                valid_groups.append(group[len(self.config.groups_prefix) :])  # type: ignore

        return valid_groups

    def login(self) -> bool:
        """This Function checks if the User has the correct Usergroup to sign in.

        Returns:
            bool: True if the user is allowed to.
        """

        if self.config.group in self._userinfo["groups"]:
            return True

        return False
