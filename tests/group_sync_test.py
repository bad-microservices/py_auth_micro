import pytest
import bcrypt
from py_auth_micro.Models import Group, User
from py_auth_micro.Core import AuthSource
from py_auth_micro import LoginHandler


@pytest.mark.asyncio
class TestGroupWorkflow:

    async def test_create_group(self, initialize_tests):
        # This is from the LoginLDAP class

        user = await User.create(
            username="TestUser", email="test@test.test", activated=True
        )

        add_groups = ["does not exist as well", "does_not_exist_1"]

        for add_group in add_groups:
            tmpgr = await Group.get_or_none(name=add_group)
            if tmpgr is None:
                tmpgr = await Group.create(name=add_group)
            await user.groups.add(tmpgr)

        groups = await Group.all().values_list("name", flat=True)
        assert groups == add_groups
        assert await user.groups == await Group.all()


    async def test_user_login(self, initialize_tests):
        salt = bcrypt.gensalt()
        hash = bcrypt.hashpw(b"Testpw", salt)
        blub = await User.create(username="Testuser", password_hash = hash, auth_type = AuthSource.LOCAL, email="test@test.com", activated=True)
        blub.save()
        lh = await LoginHandler.login("Testuser","Testpw")
        assert lh == blub