"""SDC.get_all() on SDC error responses: a failed read raises, only "no assets" is empty."""
#   Copyright 2026 Deutsche Telekom AG
#
#   Licensed under the Apache License, Version 2.0 (the "License");
#   you may not use this file except in compliance with the License.
#   You may obtain a copy of the License at
#
#       http://www.apache.org/licenses/LICENSE-2.0
#
#   Unless required by applicable law or agreed to in writing, software
#   distributed under the License is distributed on an "AS IS" BASIS,
#   WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
#   See the License for the specific language governing permissions and
#   limitations under the License.
import pytest

from onapsdk.exceptions import APIError, ResourceNotFound
from onapsdk.sdc.service import Service
from onapsdk.sdc.vl import Vl

NO_ASSETS = {"requestError": {"serviceException": {
    "messageId": "SVC4642", "text": "No %1 were found to match criteria %2",
    "variables": ["resource", "resourceType=VL"]}}}
CATALOG_NOT_READ = {"requestError": {"serviceException": {
    "messageId": "SVC4063", "text": "Error: Requested '%1' resource was not found.",
    "variables": [None]}}}
POLICY_ERROR = {"requestError": {"policyException": {
    "messageId": "POL5000", "text": "Error: Internal Server Error. Please try again later."}}}


@pytest.mark.parametrize("sdc_class", [Vl, Service])
def test_get_all_no_assets_found_is_empty(requests_mock, sdc_class):
    requests_mock.get(sdc_class._get_all_url(), status_code=404, json=NO_ASSETS)

    assert sdc_class.get_all() == []


@pytest.mark.parametrize("sdc_class", [Vl, Service])
@pytest.mark.parametrize("status, body", [
    (404, CATALOG_NOT_READ),
    (500, POLICY_ERROR),
    (500, {"servlet": "jerseyDistribution", "message": "Request failed.", "status": "500"}),
    (404, None),
    (404, {"requestError": "unexpected"}),
    (404, {"requestError": {"serviceException": {"text": "no message id"}}}),
], ids=["404-svc4063", "500-pol5000", "500-servlet", "404-no-body", "404-odd-error",
        "404-no-message-id"])
def test_get_all_failed_read_raises(requests_mock, sdc_class, status, body):
    if body is None:
        requests_mock.get(sdc_class._get_all_url(), status_code=status, text="")
    else:
        requests_mock.get(sdc_class._get_all_url(), status_code=status, json=body)

    with pytest.raises(APIError) as raised:
        sdc_class.get_all()

    assert not isinstance(raised.value, ResourceNotFound)
    assert raised.value.response_status_code == status


def test_exists_raises_when_sdc_cannot_list(requests_mock):
    requests_mock.get(Service._get_all_url(), status_code=404, json=CATALOG_NOT_READ)

    with pytest.raises(APIError):
        Service("PI25_E2E_Tests").exists()


def test_exists_is_false_when_no_assets_found(requests_mock):
    requests_mock.get(Service._get_all_url(), status_code=404, json=NO_ASSETS)

    assert Service("PI25_E2E_Tests").exists() is False
