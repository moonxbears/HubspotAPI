from command.output import print_output


def test_print_output_table(capsys):
    data = {"results": [{"a": 1, "b": 2}, {"a": 3, "b": 4}]}
    print_output(data, format="table")
    captured = capsys.readouterr()
    assert "a" in captured.out
    assert "1" in captured.out


def test_print_output_json(capsys):
    data = {"results": [{"a": 1}]}
    print_output(data, format="json")
    captured = capsys.readouterr()
    assert '"a": 1' in captured.out
