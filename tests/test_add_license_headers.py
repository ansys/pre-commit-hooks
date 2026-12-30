# Copyright (C) 2023 - 2026 Synopsys, Inc. and ANSYS, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
#
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

import argparse
from datetime import date as dt
import io
import os
from pathlib import Path
import shutil
import sys
from tempfile import NamedTemporaryFile

import git
import pytest

import ansys.pre_commit_hooks.add_license_headers as hook

git_repo = git.Repo(Path.cwd(), search_parent_directories=True)
REPO_PATH = git_repo.git.rev_parse("--show-toplevel")
START_YEAR = "2023"
DEFAULT_COPYRIGHT = "Synopsys, Inc. and ANSYS, Inc. All rights reserved."


def set_up_repo(tmp_path, template_path, template_name, license_path, license_name):
    """Move to temporary directory, set up git repo, & create test file."""
    # Change dir to tmp_path
    os.chdir(tmp_path)

    # Set up git repository in tmp_path
    repo = init_repo(tmp_path)

    # Make asset directories if using a custom license or template
    # Asset directories are .reuse and LICENSES
    make_asset_dirs(tmp_path, template_path, template_name, license_path, license_name)

    # Copy the LICENSE file to the tmp_path repo
    cp_LICENSE_file(tmp_path)

    # Create a test file in tmp_path
    tmp_file = create_test_file(tmp_path)

    return repo, tmp_file


def init_repo(tmp_path):
    # Set up git repository in tmp_path
    git.Repo.init(tmp_path)
    repo = git.Repo(tmp_path)
    repo.index.commit("initialized git repo for tmp_path")

    return repo


def make_asset_dirs(tmp_path, template_path, template_name, license_path, license_name):
    """Make asset directories if using a custom license or template."""
    if template_name != "ansys.jinja2":
        reuse_dir = Path(tmp_path) / ".reuse" / "templates"
        os.makedirs(reuse_dir)
        shutil.copyfile(template_path, f"{reuse_dir}/{template_name}")

    if license_name != "MIT.txt":
        license_dir = Path(tmp_path) / "LICENSES"
        os.makedirs(license_dir)
        shutil.copyfile(license_path, f"{license_dir}/{license_name}")


def cp_LICENSE_file(tmp_path):
    # Create LICENSE file in tmp_path repo
    license = "LICENSE"
    template_path = (
        Path(REPO_PATH) / "tests" / "test_add_license_headers_files" / "LICENSES" / license
    )
    tmp_license = Path(tmp_path) / license

    os.chdir(tmp_path)

    # Copy the LICENSE file to the tmp_path
    shutil.copyfile(template_path, tmp_license)


def create_test_file(tmp_path):
    """Create temporary file for reuse testing."""
    with NamedTemporaryFile(mode="w", delete=False, dir=tmp_path, newline="") as tmp:
        tmp.write(f"# test message\n")
        tmp.close()
        filename = tmp.name

    # Rename temporary file as a python file
    py_filename = f"{filename}.py"
    os.rename(filename, py_filename)

    return py_filename


def add_argv_run(repo, tmp_file, custom_args):
    """Git add tmp_file, pass in sys.argv arguments, and run the hook."""
    # Stage temporary python file (git add)
    repo.index.add(tmp_file)

    # Pass in custom arguments
    sys.argv[1:] = custom_args

    return hook.main()


def check_ansys_header(file_name):
    """Check file contains all copyright and license header components."""
    with open(file_name, "r", encoding="utf8") as file:
        count = 0
        for line in file:
            count += 1
            if count == 1:
                assert "Synopsys, Inc. and ANSYS, Inc." in line
            if count == 2:
                assert "MIT" in line
            if count == 5:
                assert "Permission is hereby granted" in line
            if count > 5:
                break


@pytest.mark.add_license_headers
def test_custom_start_year(tmp_path: pytest.TempPathFactory):
    """Test custom start year is in copyright line."""
    # Set template and license names
    template_name = "ansys.jinja2"
    license_name = "MIT.txt"
    template_path = Path(REPO_PATH) / ".reuse" / "templates" / template_name
    license_path = Path(REPO_PATH) / "LICENSES" / license_name

    # Set up git repository in tmp_path with temporary file
    repo, tmp_file = set_up_repo(tmp_path, template_path, template_name, license_path, license_name)
    custom_args = [tmp_file, f"--start_year={START_YEAR}"]

    # Assert the hook fails because it added the header
    assert add_argv_run(repo, tmp_file, custom_args) == 1

    with open(tmp_file, "r") as file:
        count = 0
        for line in file:
            count += 1
            # Assert the copyright line's time range is
            # from 2023 to the current year
            if count == 1:
                assert f"{START_YEAR} - {dt.today().year}" in line
            if count > 1:
                break

    os.chdir(REPO_PATH)


@pytest.mark.add_license_headers
def test_start_year_same_as_current(tmp_path: pytest.TempPathFactory):
    """Test custom start year is in copyright line."""
    # Set template and license names
    template_name = "ansys.jinja2"
    license_name = "MIT.txt"
    template_path = Path(REPO_PATH) / ".reuse" / "templates" / template_name
    license_path = Path(REPO_PATH) / "LICENSES" / license_name

    # Set up git repository in tmp_path with temporary file
    repo, tmp_file = set_up_repo(tmp_path, template_path, template_name, license_path, license_name)

    # Assert the hook fails because it added the header
    assert add_argv_run(repo, tmp_file, [tmp_file]) == 1

    with open(tmp_file, "r") as file:
        count = 0
        for line in file:
            count += 1
            # Assert the copyright line's time range is from 2023 to the current year
            if count == 1:
                assert f"Copyright (C) {dt.today().year} Synopsys, Inc. and ANSYS, Inc." in line
            if count > 1:
                break

    os.chdir(REPO_PATH)


@pytest.mark.add_license_headers
def test_custom_args(tmp_path: pytest.TempPathFactory):
    """Test custom arguments for loc, copyright, template, and license."""
    # Set template and license names
    template_name = "test_template.jinja2"
    license_name = "ECL-1.0.txt"
    template_path = (
        Path(REPO_PATH) / "tests" / "test_add_license_headers_files" / "templates" / template_name
    )
    license_path = (
        Path(REPO_PATH) / "tests" / "test_add_license_headers_files" / "LICENSES" / license_name
    )

    # Set up git repository in tmp_path with temporary file
    repo, tmp_file = set_up_repo(tmp_path, template_path, template_name, license_path, license_name)

    # Add custom arguments for sys.argv[1:]
    custom_args = [
        tmp_file,
        '--custom_copyright="Super cool copyright"',
        "--custom_template=test_template",
        "--custom_license=ECL-1.0",
    ]

    # Git add tmp_file and run hook with custom arguments
    add_argv_run(repo, tmp_file, custom_args)

    # Check that custom copyright, template, and license are in the tmp_file header
    with open(tmp_file, "r") as file:
        count = 0
        for line in file:
            count += 1
            if count == 1:
                assert "The Educational Community License" in line
            if count == 5:
                assert "Super cool copyright" in line
            if count == 6:
                assert "ECL-1.0" in line
            if count > 6:
                break

    os.chdir(REPO_PATH)


@pytest.mark.add_license_headers
def test_multiple_files(tmp_path: pytest.TempPathFactory):
    """Test reuse is run on files without headers, when one file already has header."""
    # List of files to be git added
    new_files = []

    # Set template and license names
    template_name = "ansys.jinja2"
    license_name = "MIT.txt"
    template_path = Path(REPO_PATH) / ".reuse" / "templates" / template_name
    license_path = Path(REPO_PATH) / "LICENSES" / license_name

    # Set up git repository in tmp_path with temporary file
    repo, tmp_file = set_up_repo(tmp_path, template_path, template_name, license_path, license_name)
    new_files.append(tmp_file)

    # Git add tmp_file and run hook with custom arguments
    add_argv_run(repo, new_files, new_files)

    repo.index.add([tmp_file])

    # Create two new files to run REUSE
    for i in range(0, 2):
        # Create temporary python file
        tmp_file = create_test_file(tmp_path)
        # Git add new file
        repo.index.add(tmp_file)
        # Append file to new_files list
        new_files.append(tmp_file)

    assert add_argv_run(repo, new_files, new_files) == 1

    for file in new_files:
        check_ansys_header(file)

    os.chdir(REPO_PATH)


@pytest.mark.add_license_headers
def test_main_fails(tmp_path: pytest.TempPathFactory):
    """Test reuse is being run on noncompliant file."""
    # Set template and license names
    template_name = "ansys.jinja2"
    license_name = "MIT.txt"
    template_path = Path(REPO_PATH) / ".reuse" / "templates" / template_name
    license_path = Path(REPO_PATH) / "LICENSES" / license_name

    # Set up git repository in tmp_path with temporary file
    repo, tmp_file = set_up_repo(tmp_path, template_path, template_name, license_path, license_name)
    custom_args = [tmp_file, f"--start_year={START_YEAR}"]

    assert add_argv_run(repo, tmp_file, custom_args) == 1

    check_ansys_header(tmp_file)

    os.chdir(REPO_PATH)


@pytest.mark.add_license_headers
def test_main_passes(tmp_path: pytest.TempPathFactory):
    """Test all files are compliant."""
    # Set template and license names
    template_name = "ansys.jinja2"
    license_name = "MIT.txt"
    template_path = Path(REPO_PATH) / ".reuse" / "templates" / template_name
    license_path = Path(REPO_PATH) / "LICENSES" / license_name

    # Set up git repository in tmp_path with temporary file
    repo, tmp_file = set_up_repo(tmp_path, template_path, template_name, license_path, license_name)
    tmp_license = Path(tmp_path) / "LICENSE"
    custom_args = [tmp_file, f"--start_year={START_YEAR}"]

    # Run hook on tmp_file and git add tmp_file
    add_argv_run(repo, tmp_file, custom_args) == 1
    repo.index.add([tmp_file, tmp_license])

    # Run hook on tmp_file
    assert add_argv_run(repo, tmp_file, custom_args) == 0

    check_ansys_header(tmp_file)

    os.chdir(REPO_PATH)


@pytest.mark.add_license_headers
def test_license_check():
    """Test license is checked in the header."""
    parser = argparse.ArgumentParser()
    args = hook.set_lint_args(parser)

    assert args.ignore_license_check == False


@pytest.mark.add_license_headers
def test_no_license_check(tmp_path: pytest.TempPathFactory):
    """Test license check is ignored."""
    # Set template and license names
    template_name = "copyright_only.jinja2"
    license_name = "MIT.txt"
    template_path = (
        Path(REPO_PATH) / "tests" / "test_add_license_headers_files" / "templates" / template_name
    )
    license_path = Path(REPO_PATH) / "LICENSES" / license_name

    # Set up git repository in tmp_path with temporary file
    repo, tmp_file = set_up_repo(tmp_path, template_path, template_name, license_path, license_name)
    custom_args = [tmp_file, "--ignore_license_check", "--custom_template=copyright_only"]

    assert add_argv_run(repo, tmp_file, custom_args) == 1

    with open(tmp_file, "r") as file:
        count = 0
        for line in file:
            count += 1
            # Assert that only the copyright line is in the file
            if count == 1:
                assert "Synopsys, Inc. and ANSYS, Inc." in line
            if count == 2:
                assert "MIT" not in line
            if count == 5:
                assert "Permission is hereby granted" not in line
            if count > 5:
                break

    os.chdir(REPO_PATH)


@pytest.mark.add_license_headers
def test_header_doesnt_change(tmp_path: pytest.TempPathFactory):
    """Test update header."""
    # List of files to be git added
    new_files = []

    # Set template and license names
    template_name = "ansys.jinja2"
    license_name = "MIT.txt"
    template_path = Path(REPO_PATH) / ".reuse" / "templates" / template_name
    license_path = Path(REPO_PATH) / "LICENSES" / license_name

    # Set up git repository in tmp_path with temporary file
    repo, tmp_file = set_up_repo(tmp_path, template_path, template_name, license_path, license_name)
    new_files.append(tmp_file)

    # Add header to tmp_file
    add_argv_run(repo, new_files, new_files)

    # Update header file that has no changes
    assert add_argv_run(repo, new_files, new_files) == 0

    with open(tmp_file, "r") as file:
        count = 0
        for line in file:
            count += 1
            if count == 2:
                assert "MIT" in line
            # Ensure header was updated correctly and didn't add
            # an extra SPDX-Identifier line
            if count == 3:
                assert "MIT" not in line
            if count > 3:
                break

    os.chdir(REPO_PATH)


@pytest.mark.add_license_headers
def test_update_changed_header(tmp_path: pytest.TempPathFactory):
    """Test that header is updated when the jinja file changes."""
    # List of files to be git added
    new_files = []

    # Set template and license names
    template_name = "test_template.jinja2"
    license_name = "ECL-1.0.txt"
    template_path = (
        Path(REPO_PATH) / "tests" / "test_add_license_headers_files" / "templates" / template_name
    )
    license_path = (
        Path(REPO_PATH) / "tests" / "test_add_license_headers_files" / "LICENSES" / license_name
    )

    # Set up git repository in tmp_path with temporary file
    repo, tmp_file = set_up_repo(tmp_path, template_path, template_name, license_path, license_name)
    new_files.append(tmp_file)

    # Set custom args with all files, test_template, and license
    custom_args = []

    for file in new_files:
        custom_args.append(file)

    custom_args.append("--custom_template=test_template")
    custom_args.append("--custom_license=ECL-1.0")

    add_argv_run(repo, new_files, custom_args)

    # Change jinja file
    orig_jinja = os.path.join(tmp_path, ".reuse", "templates", template_name)
    with open("tmp_jinja", "w") as tmp_jinja:
        with open(orig_jinja, "r+") as f:
            for line in f:
                if line.startswith("The Educational Community"):
                    line = line.replace("The Educational Community", "The PyAnsys Community")
                tmp_jinja.write(line)

    shutil.copyfile("tmp_jinja", orig_jinja)
    os.remove("tmp_jinja")

    # Add jinja file to list of files that have been changed
    new_files.append(orig_jinja)

    # Set custom args with all files, test_template, and license
    custom_args = []

    for file in new_files:
        custom_args.append(file)

    custom_args.append("--custom_template=test_template")
    custom_args.append("--custom_license=ECL-1.0")

    add_argv_run(repo, new_files, custom_args)

    # Check that "New Permission" is in the tmp file header
    with open(tmp_file, "r") as file:
        for line in file:
            if "The PyAnsys Community" in line:
                assert "The PyAnsys Community" in line

    os.chdir(REPO_PATH)


@pytest.mark.add_license_headers
def test_copy_assets(tmp_path: pytest.TempPathFactory):
    """Test .reuse and LICENSES folders are copied."""
    # List of files to be git added
    new_files = []

    # Set up git repository in tmp_path with temporary file
    os.chdir(tmp_path)

    # Create a test file in tmp_path
    tmp_file = create_test_file(tmp_path)

    # Initialize tmp_path as a git repository
    repo = init_repo(tmp_path)

    # Copy LICENSE file to tmp_path repo
    cp_LICENSE_file(tmp_path)

    new_files.append(tmp_file)

    # Add header to tmp_file
    assert add_argv_run(repo, new_files, new_files) == 1

    check_ansys_header(tmp_file)


@pytest.mark.add_license_headers
def test_mkdirs_and_link_creates_symlink(tmp_path):
    """Test that mkdirs_and_link creates a symlink when permissions allow."""
    src_dir = tmp_path / "hook_assets"
    src_dir.mkdir()
    src_file = src_dir / "ansys.jinja2"
    src_file.write_text("template content")

    dest_dir = tmp_path / "repo" / ".reuse" / "templates"
    asset_dir = str(dest_dir)

    hook.mkdirs_and_link(asset_dir, str(src_dir), str(dest_dir), "ansys.jinja2")

    dest_file = dest_dir / "ansys.jinja2"
    assert dest_file.exists()
    assert dest_file.read_text() == "template content"


@pytest.mark.add_license_headers
def test_mkdirs_and_link_fallback_copy_on_oserror(tmp_path, monkeypatch):
    """Test that mkdirs_and_link falls back to copying when symlink raises OSError."""
    src_dir = tmp_path / "hook_assets"
    src_dir.mkdir()
    src_file = src_dir / "ansys.jinja2"
    src_file.write_text("template content")

    dest_dir = tmp_path / "repo" / ".reuse" / "templates"
    asset_dir = str(dest_dir)

    # Simulate Windows symlink privilege error
    monkeypatch.setattr(
        Path,
        "symlink_to",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            OSError(1314, "A required privilege is not held by the client")
        ),
    )

    hook.mkdirs_and_link(asset_dir, str(src_dir), str(dest_dir), "ansys.jinja2")

    dest_file = dest_dir / "ansys.jinja2"
    assert dest_file.exists()
    assert not dest_file.is_symlink()
    assert dest_file.read_text() == "template content"


@pytest.mark.add_license_headers
def test_mkdirs_and_link_skips_existing_symlink(tmp_path):
    """Test that mkdirs_and_link skips creation when symlink points to the correct source."""
    src_dir = tmp_path / "hook_assets"
    src_dir.mkdir()
    src_file = src_dir / "ansys.jinja2"
    src_file.write_text("template content")

    dest_dir = tmp_path / "repo" / ".reuse" / "templates"
    dest_dir.mkdir(parents=True)
    dest_file = dest_dir / "ansys.jinja2"

    try:
        dest_file.symlink_to(src_file)
    except OSError:
        pytest.skip("Symlinks not supported on this platform/environment")

    mtime_before = src_file.stat().st_mtime

    hook.mkdirs_and_link(str(dest_dir), str(src_dir), str(dest_dir), "ansys.jinja2")

    # File should still exist and be unchanged
    assert dest_file.is_symlink()
    assert dest_file.read_text() == "template content"
    assert src_file.stat().st_mtime == mtime_before


@pytest.mark.add_license_headers
def test_add_header_skips_unknown_comment_style(tmp_path, monkeypatch):
    """Test add_header skips files when no comment style can be inferred."""
    test_file = tmp_path / "unknown.ext"
    test_file.write_text("content\n", encoding="utf-8")

    called = {"add_header_to_file": False}

    def _fake_add_header_to_file(**_kwargs):
        called["add_header_to_file"] = True

    monkeypatch.setattr("reuse.cli.annotate.get_comment_style", lambda _path: None)
    monkeypatch.setattr("reuse.cli.annotate.add_header_to_file", _fake_add_header_to_file)

    out = io.StringIO()
    hook.add_header(
        [DEFAULT_COPYRIGHT],
        ["MIT"],
        f"{dt.today().year}",
        str(test_file),
        "ansys.jinja2",
        True,
        out,
    )

    assert not called["add_header_to_file"]
    assert "Skipping" in out.getvalue()


@pytest.mark.add_license_headers
def test_bad_chars(tmp_path: pytest.TempPathFactory):
    # Set template and license names
    template_name = "ansys.jinja2"
    license_name = "MIT.txt"
    bad_chars_name = "bad_chars.py"
    template_path = Path(REPO_PATH) / ".reuse" / "templates" / template_name
    license_path = Path(REPO_PATH) / "LICENSES" / license_name

    # Change dir to tmp_path
    os.chdir(tmp_path)

    # Make asset directories if using a custom license or template
    # Asset directories are .reuse and LICENSES
    make_asset_dirs(tmp_path, template_path, template_name, license_path, license_name)

    # Set up git repository in tmp_path
    repo = init_repo(tmp_path)

    # Copy LICENSE file to tmp_path repo
    cp_LICENSE_file(tmp_path)

    # Copy file with bad characters to git repository
    shutil.copyfile(
        Path(REPO_PATH) / "tests" / "test_add_license_headers_files" / bad_chars_name,
        bad_chars_name,
    )

    # Assert the hook failed
    assert add_argv_run(repo, bad_chars_name, [bad_chars_name]) == 1

    # Assert the hook added the license header correctly
    check_ansys_header(bad_chars_name)

    os.chdir(REPO_PATH)


@pytest.mark.add_license_headers
def test_index_exception(tmp_path: pytest.TempPathFactory):
    # Set template and license names
    template_name = "copyright_only.jinja2"
    license_name = "MIT.txt"
    test_filename = "index_error.scss"
    template_path = (
        Path(REPO_PATH) / "tests" / "test_add_license_headers_files" / "templates" / template_name
    )
    license_path = Path(REPO_PATH) / "LICENSES" / license_name

    # Change dir to tmp_path
    os.chdir(tmp_path)

    # Make asset directories if using a custom license or template
    # Asset directories are .reuse and LICENSES
    make_asset_dirs(tmp_path, template_path, template_name, license_path, license_name)

    # Set up git repository in tmp_path
    repo = init_repo(tmp_path)

    # Copy LICENSE file to tmp_path repo
    cp_LICENSE_file(tmp_path)

    # Copy file that will cause an IndexError to git repository
    shutil.copyfile(
        Path(REPO_PATH) / "tests" / "test_add_license_headers_files" / test_filename, test_filename
    )

    custom_args = [
        test_filename,
        "--custom_template=copyright_only",
        "--custom_copyright=ANSYS, Inc. Unauthorized use, distribution, \
            or duplication is prohibited.",
        "--ignore_license_check",
        f"--start_year={START_YEAR}",
    ]

    # Assert the hook failed
    assert add_argv_run(repo, test_filename, custom_args) == 1

    # Assert the single line comment changed to
    # a multiline comment. This causes an IndexError in the hook
    with open(test_filename, "r") as file:
        count = 0
        for line in file:
            count += 1
            if count == 1:
                assert "/*" in line
            # Ensure header was updated correctly and didn't add
            # an extra SPDX-Identifier line
            if count == 2:
                assert (
                    f" * Copyright (C) 2023 - {dt.today().year} ANSYS, Inc. Unauthorized use"
                    in line
                )
            if count == 3:
                assert "*/" in line
            if count > 4:
                break

    os.chdir(REPO_PATH)


@pytest.mark.add_license_headers
def test_license_year_update(tmp_path: pytest.TempPathFactory):
    """Tests if the year in the license header is updated."""
    license = "LICENSE"
    template_path = (
        Path(REPO_PATH) / "tests" / "test_add_license_headers_files" / "LICENSES" / license
    )
    tmp_license = Path(tmp_path) / license

    # Move to temporary directory
    os.chdir(tmp_path)

    # Copy the LICENSE file to the tmp_path
    shutil.copyfile(template_path, tmp_license)

    # Set up git repository in tmp_path
    repo = init_repo(tmp_path)

    # Years to update the LICENSE file
    years = ["2022", dt.today().year, START_YEAR]

    # Check the copyright line has "2022 - {current_year}", "{current_year}"
    # and "2023 - {current_year}"
    for year in years:
        custom_args = [f"--start_year={year}"]
        # Run the hook on the tmp_license file
        add_argv_run(repo, tmp_license, custom_args)
        # Check the license year is correctly updated
        check_license_year(tmp_license, DEFAULT_COPYRIGHT, str(year), dt.today().year)
        # Git add the updated tmp_license file
        repo.index.add([tmp_license])

    os.chdir(REPO_PATH)


@pytest.mark.add_license_headers
def test_get_start_year_from_git_new_repo(tmp_path: pytest.TempPathFactory):
    """Test that get_start_year_from_git returns the current year for a brand-new repo."""
    os.chdir(tmp_path)
    repo = init_repo(tmp_path)
    year = hook.get_start_year_from_git(repo)
    assert year == dt.today().year
    os.chdir(REPO_PATH)


@pytest.mark.add_license_headers
def test_get_start_year_from_git_detects_first_commit_year(tmp_path: pytest.TempPathFactory):
    """Test that get_start_year_from_git returns the year of the *first* commit.

    Creates a repo with a backdated initial commit so the result is deterministic
    regardless of when the test suite is run.
    """
    from datetime import datetime

    os.chdir(tmp_path)
    git.Repo.init(tmp_path)
    repo = git.Repo(tmp_path)

    # Back-dated initial commit — gitpython requires timezone-aware datetimes
    from datetime import timezone

    old_date = datetime(2020, 6, 15, tzinfo=timezone.utc)
    readme = tmp_path / "README.md"
    readme.write_text("initial")
    repo.index.add([str(readme)])
    repo.index.commit("initial commit", author_date=old_date, commit_date=old_date)

    # A more recent commit — must not affect the result
    readme.write_text("updated")
    repo.index.add([str(readme)])
    repo.index.commit("recent commit")

    year = hook.get_start_year_from_git(repo)
    assert year == 2020

    os.chdir(REPO_PATH)


@pytest.mark.add_license_headers
def test_start_year_autodetected_from_git(tmp_path: pytest.TempPathFactory):
    """End-to-end test: when --start_year is omitted the hook uses the first commit year.

    A fresh repo is initialised so the first commit year equals the current year.
    Running the hook without ``--start_year`` should therefore produce a copyright
    line that contains only the current year (no range).
    """
    template_name = "ansys.jinja2"
    license_name = "MIT.txt"
    template_path = Path(REPO_PATH) / ".reuse" / "templates" / template_name
    license_path = Path(REPO_PATH) / "LICENSES" / license_name

    os.chdir(tmp_path)
    repo, tmp_file = set_up_repo(tmp_path, template_path, template_name, license_path, license_name)

    # Run the hook with NO --start_year argument
    assert add_argv_run(repo, tmp_file, [tmp_file]) == 1

    with open(tmp_file, "r") as f:
        first_line = f.readline()

    # New repo: first commit is in the current year, so the copyright should
    # contain only the current year (no multi-year range).
    assert (
        f"Copyright (C) {dt.today().year} Synopsys, Inc. and ANSYS, Inc. All rights reserved."
        in first_line
    )

    os.chdir(REPO_PATH)


@pytest.mark.add_license_headers
def test_date_update(tmp_path: pytest.TempPathFactory):
    """Test the date is correctly updated in the license header."""
    # Set template and license names
    template_name = "ansys.jinja2"
    license_name = "MIT.txt"
    template_path = Path(REPO_PATH) / ".reuse" / "templates" / template_name
    license_path = Path(REPO_PATH) / "LICENSES" / license_name

    # Move to temporary directory
    os.chdir(tmp_path)

    # Set up git repository in tmp_path with temporary file
    repo, tmp_file = set_up_repo(tmp_path, template_path, template_name, license_path, license_name)
    custom_args = [tmp_file, f"--start_year={START_YEAR}"]

    # Years to update the LICENSE file
    years = ["2022", "2023", str(dt.today().year)]

    # Check the copyright line has "2023 - {current_year}", "2022 - {current_year}"
    # and "{current_year}" (contained within the preserved range)
    for year in years:
        custom_args = [tmp_file, f"--start_year={year}"]
        # Git add tmp_file and run hook with custom arguments
        result = add_argv_run(repo, tmp_file, custom_args)
        # When the start year differs from the current year the hook must update the
        # header (return code 1).  When start_year equals the current year and files
        # already have the current year as their end year (set during earlier
        # iterations), the hook preserves the existing range and returns 0.
        if str(year) != str(dt.today().year):
            assert result == 1
        # Check the license year is correctly updated
        check_license_year(tmp_file, DEFAULT_COPYRIGHT, year, str(dt.today().year))
        # Add file with updated header
        repo.index.add([tmp_file])

    os.chdir(REPO_PATH)


def check_license_year(license_file, copyright, start_year, current_year):
    with open(license_file, "r") as file:
        for line in file:
            if copyright in line:
                if str(start_year) != str(current_year):
                    assert f"{start_year} - {current_year}" in line
                else:
                    assert str(current_year) in line
                return


def test_invalid_start_year(tmp_path: pytest.TempPathFactory):
    """Test exceptions or errors are raised when the start year is invalid."""
    template_name = "ansys.jinja2"
    license_name = "MIT.txt"
    template_path = Path(REPO_PATH) / ".reuse" / "templates" / template_name
    license_path = Path(REPO_PATH) / "LICENSES" / license_name

    # Move to temporary directory
    os.chdir(tmp_path)

    # Set up git repository in tmp_path with temporary file
    repo, tmp_file = set_up_repo(tmp_path, template_path, template_name, license_path, license_name)
    # custom_args = [tmp_file, f"--start_year={START_YEAR}"]

    # Years to update the LICENSE file
    start_years = ["not a year", "1941", str(dt.today().year + 1)]

    # Check the exceptions are raised when the start year is invalid
    for year in start_years:
        custom_args = [tmp_file, f"--start_year={year}"]
        # Assert an exception is raised if the start year is invalid
        with pytest.raises(Exception):
            add_argv_run(repo, tmp_file, custom_args)

    os.chdir(REPO_PATH)


@pytest.mark.add_license_headers
def test_no_recursion(tmp_path: pytest.TempPathFactory):
    """Test license headers with function that does not use recursion."""
    # Set template and license names
    # List of files to be git added
    new_files = []
    custom_args = []

    # Set template and license names
    template_name = "ansys.jinja2"
    license_name = "MIT.txt"
    template_path = Path(REPO_PATH) / ".reuse" / "templates" / template_name
    license_path = Path(REPO_PATH) / "LICENSES" / license_name

    # Set up git repository in tmp_path with temporary file
    repo, tmp_file = set_up_repo(tmp_path, template_path, template_name, license_path, license_name)
    new_files.append(tmp_file)
    custom_args = [tmp_file, f"--start_year={START_YEAR}"]

    # Git add tmp_file and run hook with custom arguments
    assert add_argv_run(repo, tmp_file, custom_args) == 1

    # Add file with updated header
    repo.index.add([tmp_file])

    for file in range(0, sys.getrecursionlimit() + 1):
        # Create temporary python file
        new_file = create_test_file(tmp_path)
        # Git add new file
        repo.index.add(new_file)
        # Append file to new_files list
        new_files.append(new_file)
        # Add new file without header to custom_args
        custom_args.insert(0, new_file)

    assert add_argv_run(repo, new_files, custom_args) == 1

    # Check headers are correct in all tmp_files
    for file in new_files:
        check_ansys_header(file)

    os.chdir(REPO_PATH)


def get_line_endings(tmp_file):
    """Get the line endings from the file."""
    with open(tmp_file, "rb") as file:
        # Read the file
        content = file.read()
        # Determine which line endings are in the content
        if b"\r\n" in content:
            return "Windows"
        elif b"\n" in content:
            return "Linux"
        elif b"\r" in content:
            return "Mac"


def check_apache_header(file_name):
    """Check file contains all Apache-2.0 copyright and license header components."""
    with open(file_name, "r", encoding="utf8") as file:
        content = file.read()
        assert "Synopsys, Inc. and ANSYS, Inc." in content
        assert "Apache-2.0" in content
        assert "Apache License, Version 2.0" in content
        assert "http://www.apache.org/licenses/LICENSE-2.0" in content
        # Confirm there is no MIT text in the header
        assert "Permission is hereby granted" not in content


@pytest.mark.add_license_headers
def test_apache_header_added(tmp_path: pytest.TempPathFactory):
    """Test that a file with no header gets an Apache-2.0 header when it's the custom license."""
    # Set template and license names (use default ansys template; Apache-2.0 is in assets)
    template_name = "ansys.jinja2"
    license_name = "Apache-2.0.txt"
    template_path = Path(REPO_PATH) / ".reuse" / "templates" / template_name
    license_path = (
        Path(REPO_PATH)
        / "src"
        / "ansys"
        / "pre_commit_hooks"
        / "assets"
        / "LICENSES"
        / license_name
    )

    # Set up git repository in tmp_path with temporary file
    repo, tmp_file = set_up_repo(tmp_path, template_path, template_name, license_path, license_name)
    custom_args = [tmp_file, "--custom_license=Apache-2.0"]

    # Assert the hook fails because it added the header
    assert add_argv_run(repo, tmp_file, custom_args) == 1

    check_apache_header(tmp_file)

    os.chdir(REPO_PATH)


@pytest.mark.add_license_headers
def test_mit_header_replaced_with_apache(tmp_path: pytest.TempPathFactory):
    """Test that a file with an MIT header is fully replaced with Apache-2.0 when requested."""
    # Set template and license names
    template_name = "ansys.jinja2"
    license_name = "Apache-2.0.txt"
    template_path = Path(REPO_PATH) / ".reuse" / "templates" / template_name
    license_path = (
        Path(REPO_PATH)
        / "src"
        / "ansys"
        / "pre_commit_hooks"
        / "assets"
        / "LICENSES"
        / license_name
    )

    # Set up git repository in tmp_path with temporary file
    repo, tmp_file = set_up_repo(tmp_path, template_path, template_name, license_path, license_name)

    # First, add an MIT header to the file
    mit_args = [tmp_file]
    add_argv_run(repo, tmp_file, mit_args)
    repo.index.add([tmp_file])

    # Verify the MIT header was added
    with open(tmp_file, "r") as f:
        content = f.read()
    assert "MIT" in content
    assert "Permission is hereby granted" in content

    # Now re-run with Apache-2.0 — the MIT header should be fully replaced
    apache_args = [tmp_file, "--custom_license=Apache-2.0"]
    assert add_argv_run(repo, tmp_file, apache_args) == 1

    check_apache_header(tmp_file)

    # Ensure the old MIT license text is gone
    with open(tmp_file, "r") as f:
        new_content = f.read()
    assert "Permission is hereby granted" not in new_content

    os.chdir(REPO_PATH)


@pytest.mark.add_license_headers
def test_no_duplicate_prints_on_license_switch(
    tmp_path: pytest.TempPathFactory, capsys: pytest.CaptureFixture
):
    """Test that switching from MIT to Apache-2.0 prints each changed file exactly once."""
    template_name = "ansys.jinja2"
    license_name = "Apache-2.0.txt"
    template_path = Path(REPO_PATH) / ".reuse" / "templates" / template_name
    license_path = (
        Path(REPO_PATH)
        / "src"
        / "ansys"
        / "pre_commit_hooks"
        / "assets"
        / "LICENSES"
        / license_name
    )

    repo, tmp_file = set_up_repo(tmp_path, template_path, template_name, license_path, license_name)

    # First run: add the MIT header
    add_argv_run(repo, tmp_file, [tmp_file])
    repo.index.add([tmp_file])
    capsys.readouterr()  # discard output from the MIT-header run

    # Second run: switch to Apache-2.0 — triggers the license-switch branch
    add_argv_run(repo, tmp_file, [tmp_file, "--custom_license=Apache-2.0"])

    captured = capsys.readouterr()
    file_lines = [
        line for line in captured.out.splitlines() if "Successfully changed header" in line
    ]
    assert len(file_lines) == 1, (
        f"Expected 'Successfully changed header' to appear exactly once, "
        f"but got {len(file_lines)} time(s):\n{captured.out}"
    )

    os.chdir(REPO_PATH)


@pytest.mark.add_license_headers
def test_mit_license_file_replaced_with_apache(tmp_path: pytest.TempPathFactory):
    """Test that LICENSE file is regenerated as Apache-2.0 when it's the custom license."""
    template_name = "ansys.jinja2"
    license_name = "Apache-2.0.txt"
    template_path = Path(REPO_PATH) / ".reuse" / "templates" / template_name
    license_path = (
        Path(REPO_PATH)
        / "src"
        / "ansys"
        / "pre_commit_hooks"
        / "assets"
        / "LICENSES"
        / license_name
    )

    # Set up git repository in tmp_path with temporary file (this copies a MIT LICENSE file)
    repo, tmp_file = set_up_repo(tmp_path, template_path, template_name, license_path, license_name)
    tmp_license = Path(tmp_path) / "LICENSE"

    # Confirm the starting LICENSE file is MIT
    with open(tmp_license, "r") as f:
        starting_content = f.read()
    assert "Permission is hereby granted" in starting_content

    custom_args = [tmp_file, "--custom_license=Apache-2.0"]
    add_argv_run(repo, tmp_file, custom_args)

    # Confirm the LICENSE file is now Apache-2.0
    with open(tmp_license, "r") as f:
        new_content = f.read()

    assert "Apache License" in new_content
    assert "Version 2.0" in new_content
    assert "http://www.apache.org/licenses/LICENSE-2.0" in new_content
    # MIT text must be gone
    assert "Permission is hereby granted" not in new_content

    os.chdir(REPO_PATH)


@pytest.mark.add_license_headers
def test_apache_license_year_update_preserves_boilerplate(tmp_path):
    """Test that updating the year in an Apache-2.0 LICENSE does not corrupt the boilerplate.

    Regression test: the 'January 2004' text in the Apache boilerplate header must not
    be replaced with the current year when the copyright year is updated.
    """
    hook_loc = Path(REPO_PATH) / "src" / "ansys" / "pre_commit_hooks"
    template_dir = hook_loc / "assets" / "LICENSES"
    license_file = tmp_path / "LICENSE"

    # Generate an Apache-2.0 LICENSE file with a fixed start year
    hook.generate_license_file(template_dir, "2023", license_file, "Apache-2.0")

    initial_content = license_file.read_text(encoding="utf-8")
    assert "January 2004" in initial_content
    assert "Copyright 2023 Synopsys, Inc. and ANSYS, Inc." in initial_content

    # Simulate a year-span update (e.g., a new calendar year)
    hook.update_license_file(license_file, "2023 - 2026", "Apache-2.0")

    updated_content = license_file.read_text(encoding="utf-8")
    assert "January 2004" in updated_content, (
        "The Apache boilerplate 'January 2004' must not be overwritten by the year update"
    )
    assert "Copyright 2023 - 2026 Synopsys, Inc. and ANSYS, Inc." in updated_content


@pytest.mark.add_license_headers
@pytest.mark.parametrize("license", ["MIT", "Apache-2.0"])
def test_generated_license_file_ends_with_single_newline(tmp_path, license):
    """Test that a generated LICENSE file ends with exactly one newline.

    Regression test: Jinja drops a template's trailing newline by default, so the
    generated LICENSE had no final newline and conflicted with end-of-file fixers.
    """
    template_dir = Path(REPO_PATH) / "src" / "ansys" / "pre_commit_hooks" / "assets" / "LICENSES"
    license_file = tmp_path / "LICENSE"

    hook.generate_license_file(template_dir, "2023", license_file, license)

    content = license_file.read_text(encoding="utf-8")
    assert content.endswith("\n")
    assert not content.endswith("\n\n")


@pytest.mark.add_license_headers
def test_regenerated_license_without_copyright_keeps_trailing_newline(tmp_path):
    """Test that regenerating a LICENSE without a copyright line keeps the final newline."""
    license_file = tmp_path / "LICENSE"
    mit_body = (
        Path(REPO_PATH) / "src" / "ansys" / "pre_commit_hooks" / "assets" / "LICENSES" / "MIT.txt"
    ).read_text(encoding="utf-8")
    # Drop the copyright line so the hook regenerates the file from the template.
    license_file.write_text(
        "".join(line for line in mit_body.splitlines(keepends=True) if "Copyright" not in line),
        encoding="utf-8",
    )

    hook.update_license_file(license_file, "2023 - 2026", "MIT")

    content = license_file.read_text(encoding="utf-8")
    assert f"Copyright (c) 2023 - 2026 {DEFAULT_COPYRIGHT}" in content
    assert content.endswith("SOFTWARE.\n")


@pytest.mark.add_license_headers
def test_line_endings(tmp_path: pytest.TempPathFactory):
    """Test line endings remain the same before and after running the hook."""
    # List of files to be git added
    new_files = []

    # Set template and license names
    template_name = "ansys.jinja2"
    license_name = "MIT.txt"
    template_path = Path(REPO_PATH) / ".reuse" / "templates" / template_name
    license_path = Path(REPO_PATH) / "LICENSES" / license_name

    # Set up git repository in tmp_path with temporary file
    repo, tmp_file = set_up_repo(tmp_path, template_path, template_name, license_path, license_name)
    tmp_license = Path(tmp_path) / "LICENSE"
    new_files.append(tmp_file)

    # Get the line endings from the file before the hook is run
    file_line_endings_before = get_line_endings(tmp_file)
    license_line_endings_before = get_line_endings(tmp_license)

    # Add header to tmp_file
    add_argv_run(repo, new_files, new_files)

    # Update header file that has no changes
    assert add_argv_run(repo, new_files, new_files) == 0

    # Assert line endings haven't changed
    assert file_line_endings_before == get_line_endings(tmp_file)
    assert license_line_endings_before == get_line_endings(tmp_license)

    os.chdir(REPO_PATH)


@pytest.mark.add_license_headers
def test_copyright_holder_change_replaces_not_duplicates(tmp_path: pytest.TempPathFactory):
    """Test that changing the copyright holder replaces the old line instead of adding a new one.

    Regression test: when a file already has a valid header with the *old* copyright phrase
    (e.g. 'ANSYS, Inc. and/or its affiliates.') and the hook is re-run with a new phrase
    (e.g. 'Synopsys, Inc. and ANSYS, Inc. All rights reserved.'), the header must be
    fully replaced — not duplicated — so only one copyright line exists in the file.
    """
    template_name = "ansys.jinja2"
    license_name = "MIT.txt"
    template_path = Path(REPO_PATH) / ".reuse" / "templates" / template_name
    license_path = Path(REPO_PATH) / "LICENSES" / license_name

    repo, tmp_file = set_up_repo(tmp_path, template_path, template_name, license_path, license_name)

    old_copyright = "ANSYS, Inc. and/or its affiliates."
    new_copyright = "Synopsys, Inc. and ANSYS, Inc. All rights reserved."

    # First run: add header with the *old* copyright phrase
    old_args = [tmp_file, f"--custom_copyright={old_copyright}"]
    assert add_argv_run(repo, tmp_file, old_args) == 1
    repo.index.add([tmp_file])

    with open(tmp_file, "r", encoding="utf-8") as f:
        content_after_first_run = f.read()
    assert old_copyright in content_after_first_run
    assert new_copyright not in content_after_first_run

    # Second run: re-run with the new copyright phrase (default)
    new_args = [tmp_file, f"--custom_copyright={new_copyright}"]
    assert add_argv_run(repo, tmp_file, new_args) == 1

    with open(tmp_file, "r", encoding="utf-8") as f:
        content_after_second_run = f.read()

    # The new phrase must be present
    assert new_copyright in content_after_second_run
    # The old phrase must be gone
    assert old_copyright not in content_after_second_run
    # Exactly one copyright line (no duplicates)
    copyright_line_count = sum(
        1 for line in content_after_second_run.splitlines() if "Copyright" in line
    )
    assert copyright_line_count == 1, (
        f"Expected exactly 1 copyright line, found {copyright_line_count}:\n"
        f"{content_after_second_run}"
    )

    os.chdir(REPO_PATH)


@pytest.mark.add_license_headers
def test_date_change_only_in_header(tmp_path: pytest.TempPathFactory):
    """Test the date in the header is the only content changed."""
    # Set template and license names
    template_name = "ansys.jinja2"
    license_name = "MIT.txt"
    template_path = Path(REPO_PATH) / ".reuse" / "templates" / template_name
    license_path = Path(REPO_PATH) / "LICENSES" / license_name

    # Move to temporary directory
    os.chdir(tmp_path)

    # Set up git repository in tmp_path with temporary file
    repo, tmp_file = set_up_repo(tmp_path, template_path, template_name, license_path, license_name)

    # Add content to the tmp_file
    with open(tmp_file, "a") as file:
        file.write("""def my_function():
        uuid = "{A666C3AB-D6ED-4164-8454-9D4A4C49AC52}"
        ports = "20000-20010"
        """)

    custom_args = [tmp_file, f"--start_year={START_YEAR}"]

    # Years to update the LICENSE file
    years = ["2022", "2023", str(dt.today().year)]

    # Check the copyright line has "2023 - {current_year}", "2022 - {current_year}"
    # and "{current_year}" (contained within the preserved range)
    for year in years:
        custom_args = [tmp_file, f"--start_year={year}"]
        # Git add tmp_file and run hook with custom arguments
        result = add_argv_run(repo, tmp_file, custom_args)
        # When the start year differs from the current year the hook must update the
        # header (return code 1).  When start_year equals the current year and files
        # already have the current year as their end year (set during earlier
        # iterations), the hook preserves the existing range and returns 0.
        if str(year) != str(dt.today().year):
            assert result == 1
        # Check the license year is correctly updated
        check_license_year(tmp_file, DEFAULT_COPYRIGHT, year, str(dt.today().year))

        # Check the function content wasn't changed
        with open(tmp_file, "r") as file:
            for line in file:
                print(line)
                if "uuid =" in line:
                    assert 'uuid = "{A666C3AB-D6ED-4164-8454-9D4A4C49AC52}"' in line
                elif "ports =" in line:
                    assert 'ports = "20000-20010"' in line

        # Add file with updated header
        repo.index.add([tmp_file])

    os.chdir(REPO_PATH)


def test_custom_license_not_deleted(tmp_path: pytest.TempPathFactory):
    """Test the custom license is not deleted."""
    # Set template and license names
    template_name = "ansys.jinja2"
    template_path = Path(REPO_PATH) / ".reuse" / "templates" / template_name
    license_name = "ECL-1.0.txt"
    license_path = (
        Path(REPO_PATH) / "tests" / "test_add_license_headers_files" / "LICENSES" / license_name
    )

    # Set up git repository in tmp_path with temporary file
    repo, tmp_file = set_up_repo(tmp_path, template_path, template_name, license_path, license_name)

    # Add custom arguments for sys.argv[1:]
    custom_args = [
        tmp_file,
        "--custom_license=ECL-1.0",
    ]

    # Git add tmp_file and run hook with custom arguments
    add_argv_run(repo, tmp_file, custom_args)

    # Assert the custom license still exists in the LICENSES folder
    custom_license_loc = Path(tmp_path) / "LICENSES" / "ECL-1.0.txt"
    assert custom_license_loc.is_file()

    os.chdir(REPO_PATH)
