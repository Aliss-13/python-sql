import sqlite3
import pytest
from unittest.mock import MagicMock, patch
from player_game.inventory import add_ingredient_to_inventory

@pytest.fixture

def db_cursor():

    conn = sqlite3.connect(":memory:")
    cursor = conn.cursor()

    # La fixture prépare les données
    cursor.execute("""
        CREATE TABLE inventory (
            ingredient_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL
        )
    """)

    # Le test s'exécute ici avec pytest
    yield cursor

    # Nettoyage après test
    conn.close()


def test_add_ingredient_not_in_memory(db_cursor):

    with patch("player_game.inventory.check_ingredients_achievement") as mock_achievement: 
        
        # ACT
        add_ingredient_to_inventory(db_cursor, 42, 5)

        # ASSERT
        db_cursor.execute("""
            SELECT 
                ingredient_id,
                quantity
            FROM inventory
            WHERE ingredient_id = ?
        """, (42,))

        result = db_cursor.fetchall()
        assert result == [(42, 5)]
        mock_achievement.assert_called_once_with(db_cursor)


def test_add_ingredient_in_memory(db_cursor):

    db_cursor.execute("""
        INSERT INTO inventory (ingredient_id, quantity)
        VALUES (?, ?)
    """, (12, 7))

    # ACT
    add_ingredient_to_inventory(db_cursor, 12, 3)

    # ASSERT
    db_cursor.execute("""
        SELECT quantity
        FROM inventory
        WHERE ingredient_id = ?
    """, (12,))

    result = db_cursor.fetchone()
    assert result == (10,)


def test_add_ingredient_existing():

    # ARRANGE
    cursor = MagicMock()
    cursor.fetchone.return_value = (12,)

    with patch("player_game.inventory.check_ingredients_achievement") as mock_achievement: 

        # ACT
        add_ingredient_to_inventory(cursor, 12, 3)

        # ASSERT
        assert cursor.execute.call_count == 2
        mock_achievement.assert_not_called()

        # 1. Vérification du SELECT
        sql, params = cursor.execute.call_args_list[0].args

        assert " ".join(sql.split()) == (
            "SELECT ingredient_id FROM inventory WHERE ingredient_id = ?"
        )
        assert params == (12,)

        # 2. Vérification de l'UPDATE
        sql, params = cursor.execute.call_args_list[1].args

        assert " ".join(sql.split()) == (
            "UPDATE inventory SET quantity = quantity + ? WHERE ingredient_id = ?"
        )
        assert params == (3, 12)


def test_add_ingredient_new():

    # ARRANGE
    cursor = MagicMock()
    cursor.fetchone.return_value = None

    # le chemin du patch doit pointer vers là où la fonction est utilisée (player_game.inventory) ✅ et non là où elle est définie (player_game.get_achievements) ❌
    with patch("player_game.inventory.check_ingredients_achievement") as mock_achievement: 
    
    # ACT
        add_ingredient_to_inventory(cursor, 12, 3)

    # ASSERT
        mock_achievement.assert_called_once_with(cursor)
        assert cursor.execute.call_count == 2

        # Vérification de l'INSERT
        sql, params = cursor.execute.call_args_list[1].args
        
        assert " ".join(sql.split()) == (
            "INSERT INTO inventory (ingredient_id, quantity) VALUES (?, ?)"
        )
        assert params == (12, 3)